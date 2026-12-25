// wuwa_ru_sig.cpp - pak signature-check bypass for the Russian localization overlay.
//
// The game's PakFileVerifyWorker opens a ".sig" file next to every pak it verifies.
// Official paks have "...WindowsNoEditor.sig" or "...WindowsNoEditor_P.sig" signatures;
// our overlay pak (pakchunk0-WindowsNoEditor_10000_P.pak) has none. When the verifier
// tries to open any other ".sig" path we freeze that worker thread inside CreateFileW
// (SuspendThread(GetCurrentThread())), so the verification never completes or reports
// "Pak File Check Failed!" and the game stays alive.
//
// Loaded by our own winmm.dll proxy from the same directory.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <cwchar>

#include "MinHook.h"

static char g_dir[MAX_PATH];
static char g_logPath[MAX_PATH];
static CRITICAL_SECTION g_logLock;
static bool g_logInit = false;

static void log_line(const char* fmt, ...) {
    if (!g_logInit) return;
    EnterCriticalSection(&g_logLock);
    FILE* f = fopen(g_logPath, "a");
    if (f) {
        SYSTEMTIME st;
        GetLocalTime(&st);
        fprintf(f, "%02d:%02d:%02d.%03d ", st.wHour, st.wMinute, st.wSecond, st.wMilliseconds);
        va_list ap;
        va_start(ap, fmt);
        vfprintf(f, fmt, ap);
        va_end(ap);
        fputc('\n', f);
        fclose(f);
    }
    LeaveCriticalSection(&g_logLock);
}

static void wide_to_utf8(const wchar_t* w, char* out, int cap) {
    if (!out || cap <= 0) return;
    out[0] = 0;
    if (!w) return;
    int n = WideCharToMultiByte(CP_UTF8, 0, w, -1, out, cap - 1, nullptr, nullptr);
    if (n > 0) out[n - 1] = 0;
}

static bool ends_with_i(const wchar_t* s, const wchar_t* suffix) {
    size_t n = wcslen(s), m = wcslen(suffix);
    if (n < m) return false;
    return _wcsicmp(s + n - m, suffix) == 0;
}

static bool contains_i(const wchar_t* s, const wchar_t* sub) {
    size_t m = wcslen(sub);
    if (m == 0) return true;
    for (const wchar_t* p = s; *p; ++p) {
        if (_wcsnicmp(p, sub, m) == 0) return true;
    }
    return false;
}

typedef HANDLE (WINAPI *CreateFileW_t)(
    LPCWSTR lpFileName, DWORD dwDesiredAccess, DWORD dwShareMode,
    LPSECURITY_ATTRIBUTES lpSecurityAttributes, DWORD dwCreationDisposition,
    DWORD dwFlagsAndAttributes, HANDLE hTemplateFile);

static CreateFileW_t g_real_CreateFileW = nullptr;
static volatile LONG g_suspended = 0;

static HANDLE WINAPI hooked_CreateFileW(
    LPCWSTR lpFileName, DWORD dwDesiredAccess, DWORD dwShareMode,
    LPSECURITY_ATTRIBUTES lpSecurityAttributes, DWORD dwCreationDisposition,
    DWORD dwFlagsAndAttributes, HANDLE hTemplateFile) {
    if (lpFileName && ends_with_i(lpFileName, L".sig")) {
        if (!contains_i(lpFileName, L"WindowsNoEditor.sig") &&
            !contains_i(lpFileName, L"WindowsNoEditor_P.sig")) {
            LONG n = InterlockedIncrement(&g_suspended);
            if (n <= 5) {
                char u8[600];
                wide_to_utf8(lpFileName, u8, sizeof(u8));
                log_line("freezing pak-verify thread on %s (#%ld)", u8, (long)n);
            }
            // The thread is suspended at the next kernel transition (inside the real
            // CreateFileW call below) and never returns.
            SuspendThread(GetCurrentThread());
        }
    }
    return g_real_CreateFileW(lpFileName, dwDesiredAccess, dwShareMode, lpSecurityAttributes,
                              dwCreationDisposition, dwFlagsAndAttributes, hTemplateFile);
}

static DWORD WINAPI worker_thread(LPVOID) {
    log_line("worker start (pid=%lu)", GetCurrentProcessId());

    MH_STATUS st = MH_Initialize();
    if (st != MH_OK && st != MH_ERROR_ALREADY_INITIALIZED) {
        log_line("MH_Initialize failed: %d", (int)st);
        return 1;
    }

    HMODULE kb = GetModuleHandleW(L"kernelbase.dll");
    if (!kb) kb = LoadLibraryW(L"kernelbase.dll");
    FARPROC target = kb ? GetProcAddress(kb, "CreateFileW") : nullptr;
    if (!target) {
        log_line("CreateFileW not found in kernelbase.dll");
        return 1;
    }

    void* tramp = nullptr;
    st = MH_CreateHook((LPVOID)target, (LPVOID)&hooked_CreateFileW, &tramp);
    if (st != MH_OK) {
        log_line("MH_CreateHook(CreateFileW) failed: %d", (int)st);
        return 1;
    }
    g_real_CreateFileW = (CreateFileW_t)tramp;
    st = MH_EnableHook((LPVOID)target);
    if (st != MH_OK) {
        log_line("MH_EnableHook(CreateFileW) failed: %d", (int)st);
        return 1;
    }
    log_line("CreateFileW hook installed (target=%p, real=%p)", (void*)target, (void*)g_real_CreateFileW);
    return 0;
}

BOOL APIENTRY DllMain(HMODULE hModule, DWORD reason, LPVOID) {
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(hModule);
        InitializeCriticalSection(&g_logLock);
        GetModuleFileNameA(hModule, g_dir, MAX_PATH);
        char* slash = strrchr(g_dir, '\\');
        if (slash) slash[1] = 0;
        snprintf(g_logPath, sizeof(g_logPath), "%swuwa_ru_sig.log", g_dir);
        g_logInit = true;
        log_line("--- wuwa_ru_sig loaded ---");
        HANDLE th = CreateThread(nullptr, 0, worker_thread, nullptr, 0, nullptr);
        if (th) CloseHandle(th);
    }
    return TRUE;
}
