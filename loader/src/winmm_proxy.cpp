// winmm_proxy.cpp - our own winmm.dll proxy for the Russian localization loader.
//
// - exports every System32\winmm.dll export via generated thunks (gen/winmm_thunks.S)
// - loads real System32\winmm.dll and fills the function pointers at load time
// - starts our wuwa_ru_sig.dll payload from the same directory
//
// No code or binaries from other localization projects are used.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <psapi.h>
#include <cstdio>
#include <cstdarg>
#include <cstring>

extern "C" {
typedef struct { const char* name; unsigned ordinal; void** slot; } WinmmExport;
extern WinmmExport g_winmm_exports[];
extern const int g_winmm_exports_count;
}

static HMODULE g_self = nullptr;
static HMODULE g_real = nullptr;
static char g_dir[MAX_PATH];
static char g_log[MAX_PATH];

static void log_line(const char* fmt, ...) {
    if (!g_log[0]) return;
    FILE* f = fopen(g_log, "a");
    if (!f) return;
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

static bool pointer_belongs_to(HMODULE mod, void* p) {
    MODULEINFO mi = {};
    if (!GetModuleInformation(GetCurrentProcess(), mod, &mi, sizeof(mi))) return false;
    uintptr_t a = (uintptr_t)p;
    uintptr_t b = (uintptr_t)mi.lpBaseOfDll;
    return a >= b && a < b + mi.SizeOfImage;
}

static bool resolve_real_winmm() {
    char sys[MAX_PATH] = {};
    UINT n = GetSystemDirectoryA(sys, MAX_PATH - 12);
    if (!n) {
        log_line("GetSystemDirectory failed");
        return false;
    }
    strcat(sys, "\\winmm.dll");
    HMODULE real = LoadLibraryA(sys);
    log_line("LoadLibrary(%s) -> %p (self=%p)", sys, (void*)real, (void*)g_self);
    if (!real) {
        log_line("LoadLibrary real winmm failed err=%lu", GetLastError());
        return false;
    }
    if (real == g_self) {
        log_line("ERROR: real winmm resolved to self proxy");
        return false;
    }
    g_real = real;
    int ok = 0;
    for (int i = 0; i < g_winmm_exports_count; ++i) {
        WinmmExport& e = g_winmm_exports[i];
        FARPROC fp = e.name ? GetProcAddress(real, e.name)
                            : GetProcAddress(real, (LPCSTR)(uintptr_t)e.ordinal);
        if (!fp) {
            log_line("missing export %s (ord %u)", e.name ? e.name : "(ordinal)", e.ordinal);
            continue;
        }
        *e.slot = (void*)fp;
        ++ok;
    }
    log_line("resolved %d/%d winmm exports", ok, g_winmm_exports_count);
    if (ok == 0) return false;
    // sanity: first resolved export must not point inside our own DLL
    if (pointer_belongs_to(g_self, *g_winmm_exports[0].slot)) {
        log_line("ERROR: resolved address points inside proxy DLL");
        return false;
    }
    return true;
}

static DWORD WINAPI payload_thread(LPVOID) {
    char path[MAX_PATH * 2];
    snprintf(path, sizeof(path), "%swuwa_ru_sig.dll", g_dir);
    HMODULE h = LoadLibraryA(path);
    log_line("payload LoadLibrary(%s) -> %p err=%lu", path, (void*)h, GetLastError());
    return 0;
}

BOOL APIENTRY DllMain(HMODULE hModule, DWORD reason, LPVOID) {
    if (reason == DLL_PROCESS_ATTACH) {
        g_self = hModule;
        DisableThreadLibraryCalls(hModule);
        GetModuleFileNameA(hModule, g_dir, MAX_PATH);
        char* slash = strrchr(g_dir, '\\');
        if (slash) slash[1] = 0;
        snprintf(g_log, sizeof(g_log), "%swinmm_ru.log", g_dir);
        log_line("--- winmm proxy loaded (self=%p) ---", (void*)hModule);
        resolve_real_winmm();
        HANDLE th = CreateThread(nullptr, 0, payload_thread, nullptr, 0, nullptr);
        if (th) CloseHandle(th);
    }
    return TRUE;
}
