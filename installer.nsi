; ── Telemetry Overlay Installer ─────────────────────────────────
; Requires NSIS 3.x - https://nsis.sourceforge.io/

!include "MUI2.nsh"

; ── General ──
Name "Telemetry Overlay"
OutFile "TelemetryOverlay_Setup.exe"
InstallDir "$PROGRAMFILES\TelemetryOverlay"
InstallDirRegKey HKLM "Software\TelemetryOverlay" "InstallDir"
RequestExecutionLevel admin

; ── UI ──
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TITLE "Telemetry Overlay Setup"
!define MUI_WELCOMEPAGE_TEXT "This will install Telemetry Overlay on your computer.$\r$\n$\r$\nA lightweight racing telemetry overlay that reads throttle and brake input directly from your wheel (G920, G29, Fanatec, Thrustmaster, etc.).$\r$\n$\r$\nClick Next to continue."
!define MUI_FINISHPAGE_RUN "$INSTDIR\TelemetryOverlay.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Launch Telemetry Overlay"

; ── Pages ──
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

; ── Language ──
!insertmacro MUI_LANGUAGE "English"

; ── Install Section ──
Section "Install"
    SetOutPath "$INSTDIR"

    ; Main executable
    File "dist\TelemetryOverlay.exe"

    ; Create uninstaller
    WriteUninstaller "$INSTDIR\Uninstall.exe"

    ; Start Menu shortcut
    CreateDirectory "$SMPROGRAMS\Telemetry Overlay"
    CreateShortcut "$SMPROGRAMS\Telemetry Overlay\Telemetry Overlay.lnk" "$INSTDIR\TelemetryOverlay.exe"
    CreateShortcut "$SMPROGRAMS\Telemetry Overlay\Uninstall.lnk" "$INSTDIR\Uninstall.exe"

    ; Desktop shortcut
    CreateShortcut "$DESKTOP\Telemetry Overlay.lnk" "$INSTDIR\TelemetryOverlay.exe"

    ; Registry for Add/Remove Programs
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\TelemetryOverlay" "DisplayName" "Telemetry Overlay"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\TelemetryOverlay" "UninstallString" "$\"$INSTDIR\Uninstall.exe$\""
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\TelemetryOverlay" "InstallLocation" "$INSTDIR"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\TelemetryOverlay" "Publisher" "Telemetry Overlay"
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\TelemetryOverlay" "NoModify" 1
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\TelemetryOverlay" "NoRepair" 1

    ; Save install dir
    WriteRegStr HKLM "Software\TelemetryOverlay" "InstallDir" "$INSTDIR"
SectionEnd

; ── Uninstall Section ──
Section "Uninstall"
    ; Remove files
    Delete "$INSTDIR\TelemetryOverlay.exe"
    Delete "$INSTDIR\config.json"
    Delete "$INSTDIR\Uninstall.exe"
    RMDir "$INSTDIR"

    ; Remove shortcuts
    Delete "$DESKTOP\Telemetry Overlay.lnk"
    Delete "$SMPROGRAMS\Telemetry Overlay\Telemetry Overlay.lnk"
    Delete "$SMPROGRAMS\Telemetry Overlay\Uninstall.lnk"
    RMDir "$SMPROGRAMS\Telemetry Overlay"

    ; Remove registry
    DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\TelemetryOverlay"
    DeleteRegKey HKLM "Software\TelemetryOverlay"
SectionEnd
