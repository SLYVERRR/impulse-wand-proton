#include <windows.h>
#include <wchar.h>
#include <stdio.h>
#include <stdlib.h>

static void trim_crlf(wchar_t *s) {
    size_t n = wcslen(s);
    while (n > 0 && (s[n - 1] == L'\r' || s[n - 1] == L'\n')) s[--n] = 0;
}

static wchar_t *next_line(wchar_t **cursor) {
    wchar_t *start = *cursor;
    if (!start || !*start) return L"";
    wchar_t *nl = wcschr(start, L'\n');
    if (nl) {
        *nl = 0;
        *cursor = nl + 1;
    } else {
        *cursor = start + wcslen(start);
    }
    trim_crlf(start);
    return start;
}

int WINAPI wWinMain(HINSTANCE hInst, HINSTANCE hPrev, LPWSTR lpCmdLine, int nShow) {
    wchar_t winDir[MAX_PATH], jobPath[MAX_PATH], logPath[MAX_PATH];
    GetWindowsDirectoryW(winDir, MAX_PATH);
    _snwprintf(jobPath, MAX_PATH, L"%ls\\temp\\wand_proton_job.txt", winDir);
    _snwprintf(logPath, MAX_PATH, L"%ls\\temp\\wand_launch.log", winDir);

    FILE *logf = _wfopen(logPath, L"w");

    FILE *f = _wfopen(jobPath, L"rb");
    if (!f) {
        if (logf) { fwprintf(logf, L"Failed to open job file: %ls\n", jobPath); fclose(logf); }
        return 1;
    }
    fseek(f, 0, SEEK_END);
    long sz = ftell(f);
    fseek(f, 0, SEEK_SET);
    char *raw = (char *)calloc(sz + 1, 1);
    if (sz > 0) fread(raw, 1, sz, f);
    fclose(f);

    int wlen = MultiByteToWideChar(CP_UTF8, 0, raw, -1, NULL, 0);
    wchar_t *wbuf = (wchar_t *)calloc(wlen + 1, sizeof(wchar_t));
    MultiByteToWideChar(CP_UTF8, 0, raw, -1, wbuf, wlen);
    free(raw);

    wchar_t *cur = wbuf;
    wchar_t *trainerExe  = next_line(&cur);
    wchar_t *trainerArgs = next_line(&cur);
    wchar_t *closeFlag   = next_line(&cur);
    wchar_t *gameDir     = next_line(&cur);
    wchar_t *gameCmd     = next_line(&cur);

    if (logf) {
        fwprintf(logf, L"trainerExe=%ls\ntrainerArgs=%ls\ncloseFlag=%ls\ngameDir=%ls\ngameCmd=%ls\n",
                 trainerExe, trainerArgs, closeFlag, gameDir, gameCmd);
        fflush(logf);
    }

    PROCESS_INFORMATION piTrainer = {0};
    BOOL trainerStarted = FALSE;
    if (trainerExe[0]) {
        wchar_t tCmd[8192];
        if (trainerArgs[0])
            _snwprintf(tCmd, 8192, L"\"%ls\" %ls", trainerExe, trainerArgs);
        else
            _snwprintf(tCmd, 8192, L"\"%ls\"", trainerExe);
        STARTUPINFOW si = { sizeof(si) };
        trainerStarted = CreateProcessW(NULL, tCmd, NULL, NULL, FALSE, 0, NULL, NULL, &si, &piTrainer);
        if (logf) { fwprintf(logf, L"trainerStarted=%d err=%lu\n", trainerStarted, trainerStarted ? 0 : GetLastError()); fflush(logf); }
    }

    DWORD exitCode = 0;
    if (gameCmd[0]) {
        wchar_t *cmdCopy = _wcsdup(gameCmd);
        STARTUPINFOW siGame = { sizeof(siGame) };
        PROCESS_INFORMATION piGame = {0};
        BOOL ok = CreateProcessW(NULL, cmdCopy, NULL, NULL, FALSE, 0, NULL,
                                 gameDir[0] ? gameDir : NULL, &siGame, &piGame);
        if (!ok && gameDir[0]) {
            /* Fallback without cwd in case path mapping differs */
            if (logf) { fwprintf(logf, L"game CreateProcessW with cwd failed err=%lu, retrying without cwd\n", GetLastError()); fflush(logf); }
            free(cmdCopy);
            cmdCopy = _wcsdup(gameCmd);
            ok = CreateProcessW(NULL, cmdCopy, NULL, NULL, FALSE, 0, NULL, NULL, &siGame, &piGame);
        }
        if (logf) { fwprintf(logf, L"gameStarted=%d err=%lu\n", ok, ok ? 0 : GetLastError()); fflush(logf); }
        free(cmdCopy);

        if (ok) {
            WaitForSingleObject(piGame.hProcess, INFINITE);
            GetExitCodeProcess(piGame.hProcess, &exitCode);
            CloseHandle(piGame.hThread);
            CloseHandle(piGame.hProcess);
        } else {
            exitCode = GetLastError();
        }
        if (trainerStarted) {
            if (closeFlag[0] == L'1') TerminateProcess(piTrainer.hProcess, 0);
            CloseHandle(piTrainer.hThread);
            CloseHandle(piTrainer.hProcess);
        }
    } else if (trainerStarted) {
        WaitForSingleObject(piTrainer.hProcess, INFINITE);
        GetExitCodeProcess(piTrainer.hProcess, &exitCode);
        CloseHandle(piTrainer.hThread);
        CloseHandle(piTrainer.hProcess);
    }

    if (logf) fclose(logf);
    free(wbuf);
    return (int)exitCode;
}
