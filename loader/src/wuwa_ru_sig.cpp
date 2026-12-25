// wuwa_ru_sig.cpp - pak signature-check bypass for the Russian localization overlay.
//
// The game's PakFileVerifyWorker opens a ".sig" file next to every pak it verifies.
// Official paks have "...WindowsNoEditor.sig" or "...WindowsNoEditor_P.sig" signatures;
// our overlay pak (pakchunk0-WindowsNoEditor_10000_P.pak) has none. When the verifier
// tries to open any other ".sig" path we freeze that worker thread inside CreateFileW
// (SuspendThread(GetCurrentThread())), so the verification never completes or reports
// "Pak File Check Failed!" and the game stays alive.
//
// A frozen worker thread would also block engine shutdown (the client stays alive in
// Task Manager after the window is closed). A watcher thread tracks the game's main
// window; once it is destroyed we resume the frozen verifier thread(s) and stop
// freezing further ".sig" opens, so the game exits cleanly.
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
static volatile LONG g_shutting_down = 0;

// Handles of threads frozen by our hook (normally at most one).
static CRITICAL_SECTION g_threadLock;
static HANDLE g_frozenThreads[8];
static int g_frozenCount = 0;

static void register_frozen_thread(HANDLE th) {
    if (!th) return;
    EnterCriticalSection(&g_threadLock);
    if (g_frozenCount < (int)(sizeof(g_frozenThreads) / sizeof(g_frozenThreads[0]))) {
        g_frozenThreads[g_frozenCount++] = th;
    } else {
        CloseHandle(th);
    }
    LeaveCriticalSection(&g_threadLock);
}

// Resume every frozen verifier thread. Safe to call repeatedly: ResumeThread on a
// running thread (suspend count 0) is a no-op. If clearHandles is true the stored
// handles are closed/forgotten.
static int release_frozen_threads(bool clearHandles) {
    int resumed = 0;
    EnterCriticalSection(&g_threadLock);
    for (int i = 0; i < g_frozenCount; ++i) {
        HANDLE h = g_frozenThreads[i];
        if (h) {
            DWORD prev = ResumeThread(h);
            if (prev != (DWORD)-1 && prev > 0) ++resumed;
            if (clearHandles) CloseHandle(h);
        }
        if (clearHandles) g_frozenThreads[i] = nullptr;
    }
    if (clearHandles) g_frozenCount = 0;
    LeaveCriticalSection(&g_threadLock);
    return resumed;
}

struct WindowSearch {
    DWORD pid;
    HWND best;
    LONG bestArea;
};

static BOOL CALLBACK enum_main_window(HWND hwnd, LPARAM lp) {
    WindowSearch* ws = (WindowSearch*)lp;
    DWORD pid = 0;
    GetWindowThreadProcessId(hwnd, &pid);
    if (pid != ws->pid) return TRUE;
    if (!IsWindowVisible(hwnd)) return TRUE;

    wchar_t cls[128] = {};
    GetClassNameW(hwnd, cls, 127);
    RECT rc = {};
    GetWindowRect(hwnd, &rc);
    LONG area = (rc.right - rc.left) * (rc.bottom - rc.top);
    if (area <= 0) return TRUE;

    bool unreaLike = _wcsnicmp(cls, L"UnrealWindow", 12) == 0;
    int score = (unreaLike ? 1000000000 : 0) + (int)area;
    int bestScore = ws->best ? -1 : 0;
    if (ws->best) {
        wchar_t bcls[128] = {};
        GetClassNameW(ws->best, bcls, 127);
        RECT brc = {};
        GetWindowRect(ws->best, &brc);
        LONG barea = (brc.right - brc.left) * (brc.bottom - brc.top);
        bestScore = (_wcsnicmp(bcls, L"UnrealWindow", 12) == 0 ? 1000000000 : 0) + (int)barea;
    }
    if (score > bestScore) {
        ws->best = hwnd;
        ws->bestArea = area;
    }
    return TRUE;
}

static HWND find_main_window() {
    WindowSearch ws = {};
    ws.pid = GetCurrentProcessId();
    ws.best = nullptr;
    ws.bestArea = 0;
    EnumWindows(enum_main_window, (LPARAM)&ws);
    return ws.best;
}

static DWORD WINAPI close_watcher_thread(LPVOID) {
    // Wait until the verifier has actually been frozen.
    for (;;) {
        if (InterlockedCompareExchange(&g_suspended, 0, 0) > 0) break;
        Sleep(50);
    }

    // Wait for a visible game window. Unreal can replace its startup window
    // once while loading, so keep re-tracking and only treat a sustained
    // absence of ALL visible game windows as an actual shutdown.
    HWND hwnd = nullptr;
    for (int i = 0; i < 100 && !hwnd; ++i) {
        hwnd = find_main_window();
        if (!hwnd) Sleep(200);
    }
    if (!hwnd) {
        // No visible window after ~20s: most likely the window was already
        // gone while the verifier was frozen during shutdown.
        InterlockedExchange(&g_shutting_down, 1);
        release_frozen_threads(true);
        log_line("close watcher: no visible window found, released frozen thread(s)");
        return 0;
    }
    log_line("close watcher: tracking main window %p", (void*)hwnd);

    DWORD gone_since = 0;
    for (;;) {
        Sleep(150);
        HWND cur = find_main_window();
        if (cur) {
            if (cur != hwnd) {
                log_line("close watcher: window changed %p -> %p, still running", (void*)hwnd, (void*)cur);
                hwnd = cur;
            }
            gone_since = 0;
        } else {
            DWORD now = GetTickCount();
            if (gone_since == 0) {
                gone_since = now ? now : 1;
                log_line("close watcher: no visible game window, waiting %.1fs", 2.5);
            } else if ((DWORD)(now - gone_since) >= 2500) {
                break;
            }
        }
    }

    // No game window for 2.5s -> the game is really shutting down. Resume the
    // verifier so the engine can join it and the process exits normally.
    InterlockedExchange(&g_shutting_down, 1);
    log_line("close watcher: main window closed, releasing frozen pak-verify thread(s)");
    int total = 0;
    for (int round = 0; round < 50; ++round) {
        total += release_frozen_threads(false);
        Sleep(100);
        if (round >= 5 && InterlockedCompareExchange(&g_suspended, 0, 0) == 0) break;
    }
    release_frozen_threads(true);
    log_line("close watcher: done (resumed %d time(s))", total);
    return 0;
}

static HANDLE WINAPI hooked_CreateFileW(
    LPCWSTR lpFileName, DWORD dwDesiredAccess, DWORD dwShareMode,
    LPSECURITY_ATTRIBUTES lpSecurityAttributes, DWORD dwCreationDisposition,
    DWORD dwFlagsAndAttributes, HANDLE hTemplateFile) {
    if (lpFileName && ends_with_i(lpFileName, L".sig") &&
        !contains_i(lpFileName, L"WindowsNoEditor.sig") &&
        !contains_i(lpFileName, L"WindowsNoEditor_P.sig") &&
        InterlockedCompareExchange(&g_shutting_down, 0, 0) == 0) {

        LONG n = InterlockedIncrement(&g_suspended);
        DWORD tid = GetCurrentThreadId();
        HANDLE self = OpenThread(THREAD_SUSPEND_RESUME, FALSE, tid);
        register_frozen_thread(self);
        if (n <= 5) {
            char u8[600];
            wide_to_utf8(lpFileName, u8, sizeof(u8));
            log_line("freezing pak-verify thread on %s (#%ld, tid=%lu)", u8, (long)n, (unsigned long)tid);
        }
        // Suspends at the next kernel transition; continues only when the close
        // watcher resumes us during shutdown.
        SuspendThread(GetCurrentThread());
        InterlockedDecrement(&g_suspended);
        log_line("pak-verify thread resumed (tid=%lu); letting check finish", (unsigned long)tid);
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

    HANDLE watcher = CreateThread(nullptr, 0, close_watcher_thread, nullptr, 0, nullptr);
    if (watcher) CloseHandle(watcher);
    return 0;
}

BOOL APIENTRY DllMain(HMODULE hModule, DWORD reason, LPVOID) {
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(hModule);
        InitializeCriticalSection(&g_logLock);
        InitializeCriticalSection(&g_threadLock);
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
