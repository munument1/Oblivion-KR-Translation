#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <string>
#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <cassert>
#include <cerrno>

// Only xOBSE's imports are patched. Other plugins keep their own file APIs.
static decltype(&CreateFileA) originalCreate = CreateFileA;
static decltype(&DeleteFileA) originalDelete = DeleteFileA;
static decltype(&rename) originalRename = rename;
static HANDLE logFile = INVALID_HANDLE_VALUE;
static void Log(const char* format, ...) {
 if(logFile==INVALID_HANDLE_VALUE)return;
 char buffer[2048];va_list args;va_start(args,format);
 int size=vsnprintf(buffer,sizeof(buffer),format,args);va_end(args);
 if(size>0){DWORD written;WriteFile(logFile,buffer,(DWORD)(size<2048?size:2047),&written,nullptr);FlushFileBuffers(logFile);}
}

static bool SavePath(const char* path, std::wstring& wide) {
    if (!path) return false;
    std::string name(path);
    while (name.size() >= 4 && _stricmp(name.c_str()+name.size()-4, ".bak") == 0)
        name.resize(name.size()-4);
    if (name.size() < 5 || _stricmp(name.c_str()+name.size()-5, ".obse") != 0) return false;
    int count = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, path, -1, nullptr, 0);
    if (!count) return false; // Legacy ANSI filenames retain the original API.
    wide.resize(count);
    return MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, path, -1, &wide[0], count) != 0;
}
static HANDLE WINAPI CreateSave(LPCSTR path, DWORD access, DWORD share, LPSECURITY_ATTRIBUTES security,
                               DWORD disposition, DWORD flags, HANDLE templateFile) {
    std::wstring wide;
    if (!SavePath(path, wide)) return originalCreate(path,access,share,security,disposition,flags,templateFile);
    HANDLE file = CreateFileW(wide.c_str(),access,share,security,disposition,flags,templateFile);
    DWORD error = file == INVALID_HANDLE_VALUE ? GetLastError() : 0;
    // Reads may refer to legacy ANSI-named co-saves created before this fix.
    if (file == INVALID_HANDLE_VALUE && disposition == OPEN_EXISTING && !(access & GENERIC_WRITE) &&
        (error == ERROR_FILE_NOT_FOUND || error == ERROR_PATH_NOT_FOUND)) {
        file = originalCreate(path,access,share,security,disposition,flags,templateFile);
        error = file == INVALID_HANDLE_VALUE ? GetLastError() : 0;
    }
    if (logFile) { Log("%s path=[%s] error=%lu\n", access & GENERIC_WRITE ? "write" : "read", path,error);  }
    SetLastError(error);
    return file;
}
static BOOL WINAPI DeleteSave(LPCSTR path) {
    std::wstring wide;
    return SavePath(path,wide) ? DeleteFileW(wide.c_str()) : originalDelete(path);
}
static int RenameSave(const char* from, const char* to) {
    std::wstring oldPath,newPath;
    if (!SavePath(from,oldPath) || !SavePath(to,newPath)) return originalRename(from,to);
    return _wrename(oldPath.c_str(),newPath.c_str());
}
struct OBSEInterfacePrefix { unsigned obseVersion, oblivionVersion, editorVersion, isEditor; };
struct PluginInfo { unsigned infoVersion; const char* name; unsigned version; };
static void** FindImport(HMODULE module, const char* name) {
    auto base = reinterpret_cast<BYTE*>(module);
    auto dos = reinterpret_cast<IMAGE_DOS_HEADER*>(base);
    auto nt = reinterpret_cast<IMAGE_NT_HEADERS*>(base+dos->e_lfanew);
    auto descriptor = reinterpret_cast<IMAGE_IMPORT_DESCRIPTOR*>(base+nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT].VirtualAddress);
    for (; descriptor->Name; ++descriptor) {
        if (!descriptor->OriginalFirstThunk) continue;
        auto names = reinterpret_cast<IMAGE_THUNK_DATA*>(base+descriptor->OriginalFirstThunk);
        auto addresses = reinterpret_cast<IMAGE_THUNK_DATA*>(base+descriptor->FirstThunk);
        for (; names->u1.AddressOfData; ++names,++addresses) {
            if (IMAGE_SNAP_BY_ORDINAL(names->u1.Ordinal)) continue;
            auto item = reinterpret_cast<IMAGE_IMPORT_BY_NAME*>(base+names->u1.AddressOfData);
            if (!strcmp(reinterpret_cast<char*>(item->Name),name)) return reinterpret_cast<void**>(&addresses->u1.Function);
        }
    }
    return nullptr;
}
extern "C" __declspec(dllexport) bool OBSEPlugin_Query(const OBSEInterfacePrefix* obse, PluginInfo* info) {
    info->infoVersion=1; info->name="xOBSE_CosaveUtf8"; info->version=1;
    return !obse->isEditor && obse->obseVersion >= 22;
}
static bool InstallImports(HMODULE module) {
    void** slots[]={FindImport(module,"CreateFileA"),FindImport(module,"DeleteFileA"),FindImport(module,"rename")};
    void* replacements[]={reinterpret_cast<void*>(CreateSave),reinterpret_cast<void*>(DeleteSave),reinterpret_cast<void*>(RenameSave)};
    DWORD protections[3];
    for (int i=0;i<3;++i) if (!slots[i]) return false;
    for (int i=0;i<3;++i) {
        if (!VirtualProtect(slots[i],sizeof(void*),PAGE_READWRITE,&protections[i])) {
            for (int j=i-1;j>=0;--j) { DWORD unused;VirtualProtect(slots[j],sizeof(void*),protections[j],&unused); }
            return false;
        }
    }
    originalCreate=reinterpret_cast<decltype(originalCreate)>(*slots[0]);
    originalDelete=reinterpret_cast<decltype(originalDelete)>(*slots[1]);
    originalRename=reinterpret_cast<decltype(originalRename)>(*slots[2]);
    // Several imports share a page. Write every slot before restoring page protection.
    for (int i=0;i<3;++i) InterlockedExchangePointer(slots[i],replacements[i]);
    for (int i=2;i>=0;--i) {
        DWORD unused;VirtualProtect(slots[i],sizeof(void*),protections[i],&unused);
    }
    if (logFile) { Log("Installed UTF8 co-save create/read/delete/rename support\n"); }
    return true;
}
extern "C" __declspec(dllexport) bool OBSEPlugin_Load(const OBSEInterfacePrefix*) {
    logFile=CreateFileW(L"xOBSE_CosaveUtf8.log",GENERIC_WRITE,FILE_SHARE_READ,nullptr,CREATE_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
    char encoding[32];
    GetPrivateProfileStringA("obCJK","ActiveCodePage","UTF8",encoding,sizeof(encoding),"Data\\OBSE\\Plugins\\obCJK\\obCJK.ini");
    if (_stricmp(encoding,"UTF8") && _stricmp(encoding,"UTF-8") && strcmp(encoding,"65001")) {
        if (logFile) { Log("Inactive: code page %s\n",encoding); }
        return true;
    }
    HMODULE module=GetModuleHandleA("obse_1_2_416.dll");
    if (!module) return false;
    return InstallImports(module);
}
#ifdef SELF_TEST
int main() {
    assert(InstallImports(GetModuleHandleA(nullptr)));
    const char* name=u8"세이브 검증.obse";
    const char* backup=u8"세이브 검증.obse.bak";
    std::wstring wide;
    assert(SavePath(name,wide));
    assert(!SavePath("unrelated.txt",wide));
    assert(!SavePath("bad\xff.obse",wide));
    assert(SavePath("backup.obse.bak.bak",wide));
    HANDLE file=CreateFileA(name,GENERIC_WRITE,0,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr);
    assert(file!=INVALID_HANDLE_VALUE);
    DWORD bytes;assert(WriteFile(file,"OBSE",4,&bytes,nullptr) && bytes==4);CloseHandle(file);
    assert(rename(name,backup)==0);
    file=CreateFileA(backup,GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);
    assert(file!=INVALID_HANDLE_VALUE);
    char data[4];assert(ReadFile(file,data,4,&bytes,nullptr) && bytes==4 && memcmp(data,"OBSE",4)==0);CloseHandle(file);
    assert(rename(backup,name)==0);
    assert(DeleteFileA(name));
    assert(!DeleteFileA(name));
    assert(FindImport(GetModuleHandleA(nullptr),"CreateFileA"));
    puts("UTF8 create/read/backup/rename/delete and xOBSE import installation passed");
}
#endif
