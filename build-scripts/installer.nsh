# AI Girlfriend Assistant - NSIS Installer Script
# Custom installer configuration for Windows

!include "MUI2.nsh"
!include "FileFunc.nsh"

# Installer configuration
!define PRODUCT_NAME "AI Girlfriend Assistant"
!define PRODUCT_VERSION "1.0.0"
!define PRODUCT_PUBLISHER "AI Girlfriend Assistant Team"
!define PRODUCT_WEB_SITE "https://github.com/ai-girlfriend-assistant"
!define PRODUCT_DIR_REGKEY "Software\Microsoft\Windows\CurrentVersion\App Paths\ai-girlfriend-assistant.exe"
!define PRODUCT_UNINST_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\${PRODUCT_NAME}"

# Installer attributes
Name "${PRODUCT_NAME} ${PRODUCT_VERSION}"
OutFile "AI Girlfriend Assistant Setup ${PRODUCT_VERSION}.exe"
InstallDir "$PROGRAMFILES64\AI Girlfriend Assistant"
InstallDirRegKey HKLM "${PRODUCT_DIR_REGKEY}" ""
ShowInstDetails show
ShowUnInstDetails show

# Request administrator privileges
RequestExecutionLevel admin

# Modern UI configuration
!define MUI_ABORTWARNING
!define MUI_ICON "electron-app\public\icon.ico"
!define MUI_UNICON "electron-app\public\icon.ico"

# Welcome page
!insertmacro MUI_PAGE_WELCOME

# License page
!insertmacro MUI_PAGE_LICENSE "LICENSE"

# Components page
!insertmacro MUI_PAGE_COMPONENTS

# Directory page
!insertmacro MUI_PAGE_DIRECTORY

# Start menu page
!define MUI_STARTMENUPAGE_REGISTRY_ROOT "HKLM"
!define MUI_STARTMENUPAGE_REGISTRY_KEY "${PRODUCT_UNINST_KEY}"
!define MUI_STARTMENUPAGE_REGISTRY_VALUENAME "NSIS:StartMenuDir"
!insertmacro MUI_PAGE_STARTMENU Application $STARTMENU_FOLDER

# Installation page
!insertmacro MUI_PAGE_INSTFILES

# Finish page
!define MUI_FINISHPAGE_RUN "$INSTDIR\AI Girlfriend Assistant.exe"
!insertmacro MUI_PAGE_FINISH

# Uninstaller pages
!insertmacro MUI_UNPAGE_INSTFILES

# Language files
!insertmacro MUI_LANGUAGE "English"

# Installer sections
Section "Core Application" SecCore
    SectionIn RO
    
    # Set output path to the installation directory
    SetOutPath "$INSTDIR"
    
    # Install main application files
    File /r "electron-app\dist\*"
    
    # Install Python backend
    SetOutPath "$INSTDIR\resources\backend"
    File /r "build\python-backend\*"
    
    # Install default models directory
    SetOutPath "$INSTDIR\resources\models"
    File /r "build\models\*"
    
    # Install default data directory
    SetOutPath "$INSTDIR\resources\data"
    File /r "build\data\*"
    
    # Create application data directory
    CreateDirectory "$APPDATA\AI Girlfriend Assistant"
    CreateDirectory "$APPDATA\AI Girlfriend Assistant\data"
    CreateDirectory "$APPDATA\AI Girlfriend Assistant\models"
    CreateDirectory "$APPDATA\AI Girlfriend Assistant\logs"
    
    # Copy default configuration
    CopyFiles "$INSTDIR\resources\data\default-config.json" "$APPDATA\AI Girlfriend Assistant\config.json"
    
    # Register application
    WriteRegStr HKLM "${PRODUCT_DIR_REGKEY}" "" "$INSTDIR\AI Girlfriend Assistant.exe"
    WriteRegStr HKLM "${PRODUCT_UNINST_KEY}" "DisplayName" "$(^Name)"
    WriteRegStr HKLM "${PRODUCT_UNINST_KEY}" "UninstallString" "$INSTDIR\uninst.exe"
    WriteRegStr HKLM "${PRODUCT_UNINST_KEY}" "DisplayIcon" "$INSTDIR\AI Girlfriend Assistant.exe"
    WriteRegStr HKLM "${PRODUCT_UNINST_KEY}" "DisplayVersion" "${PRODUCT_VERSION}"
    WriteRegStr HKLM "${PRODUCT_UNINST_KEY}" "URLInfoAbout" "${PRODUCT_WEB_SITE}"
    WriteRegStr HKLM "${PRODUCT_UNINST_KEY}" "Publisher" "${PRODUCT_PUBLISHER}"
    
    # Calculate installed size
    ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
    IntFmt $0 "0x%08X" $0
    WriteRegDWORD HKLM "${PRODUCT_UNINST_KEY}" "EstimatedSize" "$0"
    
    # Create uninstaller
    WriteUninstaller "$INSTDIR\uninst.exe"
SectionEnd

Section "Desktop Shortcut" SecDesktop
    CreateShortCut "$DESKTOP\AI Girlfriend Assistant.lnk" "$INSTDIR\AI Girlfriend Assistant.exe"
SectionEnd

Section "Start Menu Shortcuts" SecStartMenu
    !insertmacro MUI_STARTMENU_WRITE_BEGIN Application
    CreateDirectory "$SMPROGRAMS\$STARTMENU_FOLDER"
    CreateShortCut "$SMPROGRAMS\$STARTMENU_FOLDER\AI Girlfriend Assistant.lnk" "$INSTDIR\AI Girlfriend Assistant.exe"
    CreateShortCut "$SMPROGRAMS\$STARTMENU_FOLDER\Uninstall.lnk" "$INSTDIR\uninst.exe"
    !insertmacro MUI_STARTMENU_WRITE_END
SectionEnd

Section "Visual C++ Redistributable" SecVCRedist
    # Download and install Visual C++ Redistributable if needed
    SetOutPath "$TEMP"
    NSISdl::download "https://aka.ms/vs/17/release/vc_redist.x64.exe" "$TEMP\vc_redist.x64.exe"
    Pop $R0
    StrCmp $R0 "success" +2
    MessageBox MB_OK "Failed to download Visual C++ Redistributable. Please install it manually."
    
    ExecWait "$TEMP\vc_redist.x64.exe /quiet /norestart"
    Delete "$TEMP\vc_redist.x64.exe"
SectionEnd

# Section descriptions
!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
!insertmacro MUI_DESCRIPTION_TEXT ${SecCore} "Core application files (required)"
!insertmacro MUI_DESCRIPTION_TEXT ${SecDesktop} "Create a desktop shortcut"
!insertmacro MUI_DESCRIPTION_TEXT ${SecStartMenu} "Create start menu shortcuts"
!insertmacro MUI_DESCRIPTION_TEXT ${SecVCRedist} "Install Visual C++ Redistributable (recommended)"
!insertmacro MUI_FUNCTION_DESCRIPTION_END

# Installer functions
Function .onInit
    # Check if application is already running
    System::Call 'kernel32::CreateMutexA(i 0, i 0, t "AIGirlfriendAssistantMutex") i .r1 ?e'
    Pop $R0
    StrCmp $R0 0 +3
    MessageBox MB_OK|MB_ICONEXCLAMATION "AI Girlfriend Assistant is already running. Please close it and try again."
    Abort
    
    # Check Windows version
    ${IfNot} ${AtLeastWin10}
        MessageBox MB_OK|MB_ICONSTOP "This application requires Windows 10 or later."
        Abort
    ${EndIf}
    
    # Check system architecture
    ${If} ${RunningX64}
        SetRegView 64
    ${Else}
        MessageBox MB_OK|MB_ICONSTOP "This application requires a 64-bit version of Windows."
        Abort
    ${EndIf}
    
    # Check available disk space (minimum 2GB)
    ${DriveSpace} "$INSTDIR" "/D=F /S=M" $R0
    IntCmp $R0 2048 +3 +1 +3
    MessageBox MB_OK|MB_ICONSTOP "Insufficient disk space. At least 2GB of free space is required."
    Abort
FunctionEnd

Function .onInstSuccess
    # Create first-run marker
    FileOpen $0 "$APPDATA\AI Girlfriend Assistant\first-run.marker" w
    FileWrite $0 "This file indicates the application has been installed but not yet run."
    FileClose $0
    
    # Set up Windows Defender exclusions (optional)
    MessageBox MB_YESNO "Would you like to add AI Girlfriend Assistant to Windows Defender exclusions for better performance?" IDNO +2
    ExecWait 'powershell.exe -Command "Add-MpPreference -ExclusionPath \"$INSTDIR\""'
FunctionEnd

# Uninstaller section
Section Uninstall
    # Stop application if running
    KillProcDLL::KillProc "ai-girlfriend-assistant.exe"
    
    # Remove application files
    RMDir /r "$INSTDIR"
    
    # Remove shortcuts
    Delete "$DESKTOP\AI Girlfriend Assistant.lnk"
    
    !insertmacro MUI_STARTMENU_GETFOLDER Application $STARTMENU_FOLDER
    Delete "$SMPROGRAMS\$STARTMENU_FOLDER\AI Girlfriend Assistant.lnk"
    Delete "$SMPROGRAMS\$STARTMENU_FOLDER\Uninstall.lnk"
    RMDir "$SMPROGRAMS\$STARTMENU_FOLDER"
    
    # Remove registry entries
    DeleteRegKey HKLM "${PRODUCT_UNINST_KEY}"
    DeleteRegKey HKLM "${PRODUCT_DIR_REGKEY}"
    
    # Ask user if they want to remove user data
    MessageBox MB_YESNO "Do you want to remove all user data including conversations, models, and settings? This cannot be undone." IDNO +2
    RMDir /r "$APPDATA\AI Girlfriend Assistant"
    
    SetAutoClose true
SectionEnd

Function un.onInit
    MessageBox MB_ICONQUESTION|MB_YESNO|MB_DEFBUTTON2 "Are you sure you want to completely remove $(^Name) and all of its components?" IDYES +2
    Abort
FunctionEnd

Function un.onUninstSuccess
    HideWindow
    MessageBox MB_ICONINFORMATION|MB_OK "$(^Name) was successfully removed from your computer."
FunctionEnd