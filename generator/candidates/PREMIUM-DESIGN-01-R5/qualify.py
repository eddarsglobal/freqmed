#!/usr/bin/env python3
"""Build a separate unsigned native UI candidate, preserving R4/R5 and all physical gates."""
import hashlib
import importlib.util
import json
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT=pathlib.Path(__file__).resolve().parent
REPO=ROOT.parents[2]
R4="9db7bbe6fdb6eee8775fca4cc81c67838d271421"
R3="cb1d87eac8bbfc99cbb4c0ffc2e47a6a970a187d"
NEW="62cde51a1dc13bc09214d6240cce822487bbe749"
def verify(data,pin):
    if hashlib.sha1(("blob %d"%len(data)).encode()+b"\0"+data).hexdigest()!=pin:
        raise ValueError("SOURCE_IDENTITY")
    return data
def historical(ref,path,pin):
    return verify(subprocess.check_output(["git","-C",str(REPO),"show",ref+":"+path],timeout=30),pin)
EXTRA={
"en":["Appearance","System","Light","Dark"],
"fr":["Apparence","Système","Clair","Sombre"],
"de":["Erscheinungsbild","System","Hell","Dunkel"],
"ar":["المظهر","النظام","فاتح","داكن"],
"pt":["Aparência","Sistema","Claro","Escuro"],
"es":["Apariencia","Sistema","Claro","Oscuro"],
"hr":["Izgled","Sustav","Svijetlo","Tamno"],
"it":["Aspetto","Sistema","Chiaro","Scuro"],
"zh-Hans":["外观","系统","浅色","深色"],
"ko":["화면 모드","시스템","라이트","다크"]}
DASH_KEYS=tuple(["dashboard","acoustic","electromagnetic","not_authorized","hardware","reports","settings","device_model","system_version","reported_rate","effective_rate","available_ports","samples","captured_at","not_verified","language"])
DASH={
  "en": [
    "Dashboard",
    "Acoustic",
    "Electromagnetic",
    "Not authorized",
    "Hardware",
    "Reports",
    "Settings",
    "Device model",
    "iOS version",
    "Reported sample rate",
    "Measured sample rate",
    "Reported available ports",
    "Samples acquired",
    "Captured at (UTC)",
    "Not verified",
    "Language"
  ],
  "fr": [
    "Tableau de bord",
    "Acoustique",
    "Électromagnétique",
    "Non autorisé",
    "Matériel",
    "Rapports",
    "Réglages",
    "Modèle de l’appareil",
    "Version iOS",
    "Échantillonnage déclaré",
    "Échantillonnage mesuré",
    "Ports disponibles déclarés",
    "Échantillons acquis",
    "Collecte (UTC)",
    "Non vérifié",
    "Langue"
  ],
  "de": [
    "Übersicht",
    "Akustik",
    "Elektromagnetik",
    "Nicht autorisiert",
    "Hardware",
    "Berichte",
    "Einstellungen",
    "Gerätemodell",
    "iOS-Version",
    "Gemeldete Abtastrate",
    "Gemessene Abtastrate",
    "Gemeldete verfügbare Anschlüsse",
    "Erfasste Samples",
    "Erfasst (UTC)",
    "Nicht verifiziert",
    "Sprache"
  ],
  "ar": [
    "لوحة التحكم",
    "الصوتيات",
    "الكهرومغناطيسية",
    "غير مصرح به",
    "الأجهزة",
    "التقارير",
    "الإعدادات",
    "طراز الجهاز",
    "إصدار iOS",
    "معدل أخذ العينات المبلغ عنه",
    "معدل أخذ العينات المقاس",
    "المنافذ المتاحة المبلغ عنها",
    "العينات الملتقطة",
    "وقت الالتقاط (UTC)",
    "غير متحقق منه",
    "اللغة"
  ],
  "pt": [
    "Painel",
    "Acústica",
    "Eletromagnética",
    "Não autorizado",
    "Hardware",
    "Relatórios",
    "Definições",
    "Modelo do dispositivo",
    "Versão do iOS",
    "Taxa de amostragem declarada",
    "Taxa de amostragem medida",
    "Portas disponíveis declaradas",
    "Amostras adquiridas",
    "Recolha (UTC)",
    "Não verificado",
    "Idioma"
  ],
  "es": [
    "Panel",
    "Acústica",
    "Electromagnética",
    "No autorizado",
    "Hardware",
    "Informes",
    "Ajustes",
    "Modelo del dispositivo",
    "Versión de iOS",
    "Frecuencia de muestreo declarada",
    "Frecuencia de muestreo medida",
    "Puertos disponibles declarados",
    "Muestras adquiridas",
    "Captura (UTC)",
    "No verificado",
    "Idioma"
  ],
  "hr": [
    "Nadzorna ploča",
    "Akustika",
    "Elektromagnetika",
    "Nije odobreno",
    "Hardver",
    "Izvješća",
    "Postavke",
    "Model uređaja",
    "Verzija iOS-a",
    "Prijavljena frekvencija uzorkovanja",
    "Izmjerena frekvencija uzorkovanja",
    "Prijavljeni dostupni priključci",
    "Prikupljeni uzorci",
    "Vrijeme snimanja (UTC)",
    "Nije potvrđeno",
    "Jezik"
  ],
  "it": [
    "Panoramica",
    "Acustica",
    "Elettromagnetica",
    "Non autorizzato",
    "Hardware",
    "Rapporti",
    "Impostazioni",
    "Modello dispositivo",
    "Versione iOS",
    "Frequenza di campionamento dichiarata",
    "Frequenza di campionamento misurata",
    "Porte disponibili dichiarate",
    "Campioni acquisiti",
    "Acquisizione (UTC)",
    "Non verificato",
    "Lingua"
  ],
  "zh-Hans": [
    "仪表板",
    "声学",
    "电磁",
    "未授权",
    "硬件",
    "报告",
    "设置",
    "设备型号",
    "iOS 版本",
    "报告的采样率",
    "测得的采样率",
    "报告的可用端口",
    "已采集样本",
    "采集时间（UTC）",
    "未验证",
    "语言"
  ],
  "ko": [
    "대시보드",
    "음향",
    "전자기",
    "승인되지 않음",
    "하드웨어",
    "보고서",
    "설정",
    "기기 모델",
    "iOS 버전",
    "보고된 샘플링 속도",
    "측정된 샘플링 속도",
    "보고된 사용 가능 포트",
    "수집된 샘플",
    "수집 시간 (UTC)",
    "검증되지 않음",
    "언어"
  ]
}
REFINE_KEYS=("none_reported","integrity","integrity_checked","version")
REFINE={
  "en": [
    "None reported",
    "Integrity",
    "SHA-256 matches",
    "Version"
  ],
  "fr": [
    "Aucun déclaré",
    "Intégrité",
    "SHA-256 concordant",
    "Version"
  ],
  "de": [
    "Keine gemeldet",
    "Integrität",
    "SHA-256 stimmt überein",
    "Version"
  ],
  "ar": [
    "لم يُبلّغ عن أي منها",
    "السلامة",
    "تطابق SHA-256",
    "الإصدار"
  ],
  "pt": [
    "Nenhum declarado",
    "Integridade",
    "SHA-256 correspondente",
    "Versão"
  ],
  "es": [
    "Ninguno declarado",
    "Integridad",
    "SHA-256 coincide",
    "Versión"
  ],
  "hr": [
    "Nema prijavljenih",
    "Integritet",
    "SHA-256 se podudara",
    "Verzija"
  ],
  "it": [
    "Nessuna dichiarata",
    "Integrità",
    "SHA-256 corrispondente",
    "Versione"
  ],
  "zh-Hans": [
    "未报告",
    "完整性",
    "SHA-256 匹配",
    "版本"
  ],
  "ko": [
    "보고된 항목 없음",
    "무결성",
    "SHA-256 일치",
    "버전"
  ]
}
def main():
    if len(sys.argv)!=2 or sys.platform!="darwin":
        raise SystemExit("USAGE_MAC: qualify.py NEW_OUTPUT_DIRECTORY")
    source=verify((ROOT/"Companion.swift").read_bytes(),NEW)
    old=historical(R4,"generator/candidates/BENCH-08-R4/Companion.swift","7b4035709ac3d33e2dd0cc004dc1df345173565d")
    marker=b"@MainActor\nprivate struct CompanionView: View {"
    prefix=old.split(marker)[0]
    if old.count(marker)!=1 or not source.startswith(prefix) or source.count(marker)!=1:
        raise ValueError("R4_LOGIC_CHANGED")
    if any(x in source[len(prefix):] for x in (b"setActive(",b"setCategory(",b"requestRecordPermission",b"AVAudioEngine",b"AVAudioRecorder",b"installTap(",b"URLSession",b"NWConnection")):
        raise ValueError("ACTIVE_API")
    print("PREMIUM_R4_LOGIC_BYTES=PASS",flush=True)
    parent=historical(R3,"generator/candidates/BENCH-08-R3/AppleCapability.swift","90e2d17ac1ef7e802d936a8ff8085f5e6e307c87")
    build_helper=historical(R4,"generator/candidates/BENCH-08-R4/qualify.py","2557dfec3ad3a5d15716a6c02a3831ecf4e168cb")
    print("PREMIUM_SOURCE_PINS=4/4 PASS",flush=True)
    dev=pathlib.Path(subprocess.check_output(["/usr/bin/xcode-select","-p"],text=True,timeout=10).strip())
    sdk=dev/"Platforms/iPhoneOS.platform/Developer/SDKs/iPhoneOS.sdk"
    swift=dev/"Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc"
    if not sdk.is_dir() or not swift.is_file():raise ValueError("EXISTING_IPHONEOS_SDK_REQUIRED")
    out=pathlib.Path(sys.argv[1]).resolve();out.mkdir(mode=0o700,parents=False,exist_ok=False)
    app=out/"FREQMEDCompanion.app";app.mkdir()
    with tempfile.TemporaryDirectory(prefix="freqmed_premium_") as tmp:
        w=pathlib.Path(tmp)
        f=w/"r4_build.py";f.write_bytes(build_helper)
        spec=importlib.util.spec_from_file_location("r4_build",f)
        helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
        if set(EXTRA)!=set(helper.STRINGS) or any(len(v)!=4 for v in EXTRA.values()):raise ValueError("LOCALE_COVERAGE")
        helper.KEYS+=("appearance","appearance_system","appearance_light","appearance_dark")
        if set(DASH)!=set(EXTRA) or any(len(v)!=len(DASH_KEYS) for v in DASH.values()):raise ValueError("DASH_LOCALE_COVERAGE")
        if set(REFINE)!=set(EXTRA) or any(len(v)!=len(REFINE_KEYS) for v in REFINE.values()):raise ValueError("REFINE_LOCALE_COVERAGE")
        helper.KEYS+=DASH_KEYS+REFINE_KEYS
        for lang in EXTRA:helper.STRINGS[lang]+=EXTRA[lang]+DASH[lang]+REFINE[lang]
        helper.resources(app)
        import plistlib
        info=plistlib.loads((app/"Info.plist").read_bytes())
        # Preserve the canonical App ID; this separate build is never installed by this script.
        if info["CFBundleIdentifier"]!="com.eddarsglobal.freqmed.companion":raise ValueError("BUNDLE_ID")
        info["CFBundleShortVersionString"]="0.4.0"
        (app/"Info.plist").write_bytes(plistlib.dumps(info))
        subprocess.run(["/usr/bin/plutil","-lint",str(app/"Info.plist")],check=True)
        (w/"AppleCapability.swift").write_bytes(parent)
        exe=app/"FREQMEDCompanion"
        subprocess.run([str(swift),"-target","arm64-apple-ios15.0","-sdk",str(sdk),
                        "-parse-as-library","-module-name","FREQMEDCompanion","-O",
                        "-module-cache-path",str(w/"cache"),"-Xlinker","-no_adhoc_codesign",
                        str(w/"AppleCapability.swift"),str(ROOT/"Companion.swift"),"-o",str(exe)],check=True,timeout=180)
    if subprocess.check_output(["/usr/bin/lipo","-archs",str(exe)],text=True).strip()!="arm64":raise ValueError("ARCHITECTURE")
    commands=subprocess.check_output(["/usr/bin/otool","-l",str(exe)],text=True)
    if not re.search(r"(?m)^\s*platform\s+(?:IOS|iOS|2)\s*$",commands) or "LC_CODE_SIGNATURE" in commands:raise ValueError("PLATFORM_OR_SIGNATURE")
    if (app/"_CodeSignature").exists() or (app/"embedded.mobileprovision").exists():raise ValueError("SIGNATURE")
    report={"schema":"freqmed.premium-design-01-r5.build.v1","status":"PASS_UNSIGNED_ARM64_IPHONEOS",
            "source_blob":NEW,"r4_logic_preserved":True,"bundle_id":info["CFBundleIdentifier"],
            "files":{str(p.relative_to(app)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(app.rglob("*")) if p.is_file()},
            "languages":list(EXTRA),"localized_keys":33,"signed":False,"deployed":False,
            "native_ui_runtime":"NOT_TESTED","physical_admission":"HARD_DENIED","g2":"NOT_CERTIFIED","g3":"NOT_AUTHORIZED"}
    with (out/"BUILD_EVIDENCE.json").open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,sort_keys=True);f.write("\n")
    print("PREMIUM_BUILD=PASS_UNSIGNED_ARM64_IPHONEOS",flush=True)
    print("PREMIUM_NATIVE_VISUAL=NOT_TESTED",flush=True)
    print("PHYSICAL_ADMISSION=HARD_DENIED\nHISTORICAL_TESTS_REPEATED=NONE",flush=True)
if __name__=="__main__":main()
