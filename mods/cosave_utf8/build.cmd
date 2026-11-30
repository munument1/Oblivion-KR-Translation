@echo off
where cl >nul 2>&1
if errorlevel 1 (
 echo Run this script from an x86 Native Tools Command Prompt for Visual Studio.
 exit /b 1
)
cl /nologo /std:c++17 /utf-8 /EHsc /W4 /MT /LD CosaveUtf8.cpp /link /OUT:xOBSE_CosaveUtf8.dll
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /utf-8 /EHsc /W4 /MD /DSELF_TEST CosaveUtf8.cpp /Fe:CosaveUtf8Test.exe
if errorlevel 1 exit /b 1
CosaveUtf8Test.exe
if errorlevel 1 exit /b 1
