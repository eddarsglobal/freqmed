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
NEW="7b19fb0d67e9c1cd9581a6142fb5d7f9921e0df1"
R61="7103399512ed195c7de9a6b90144922b0047a0ee"
EM="0412c0fbe2b54298a3b1dd346c78d3b56dda0e63"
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
WORK_KEYS=tuple(["admission","output_permission","qualified_device","approved_limits","independent_measurement","dedicated_em","em_boundary","command_parameters","frequency_hz","duration_seconds","command_unavailable"])
WORK={
  "en": [
    "Admission",
    "Output permission",
    "Qualified device",
    "Approved limits",
    "Independent measurement",
    "Dedicated EM equipment",
    "No qualified EM interface has been established. Phone radios are not arbitrary frequency generators.",
    "Command parameters",
    "Frequency (Hz)",
    "Duration (s)",
    "Commands unavailable until hardware and safety admission."
  ],
  "fr": [
    "Admission",
    "Autorisation de sortie",
    "Appareil qualifié",
    "Limites approuvées",
    "Mesure indépendante",
    "Équipement EM dédié",
    "Aucune interface EM qualifiée n’est établie. Les radios du téléphone ne sont pas des générateurs de fréquence arbitraire.",
    "Paramètres de commande",
    "Fréquence (Hz)",
    "Durée (s)",
    "Commandes indisponibles avant qualification matérielle et de sûreté."
  ],
  "de": [
    "Freigabe",
    "Ausgabeberechtigung",
    "Qualifiziertes Gerät",
    "Genehmigte Grenzen",
    "Unabhängige Messung",
    "Dedizierte EM-Ausrüstung",
    "Keine qualifizierte EM-Schnittstelle nachgewiesen. Telefonfunk ist kein beliebiger Frequenzgenerator.",
    "Steuerparameter",
    "Frequenz (Hz)",
    "Dauer (s)",
    "Steuerung erst nach Hardware- und Sicherheitsfreigabe."
  ],
  "ar": [
    "القبول",
    "إذن الإخراج",
    "جهاز مؤهل",
    "حدود معتمدة",
    "قياس مستقل",
    "معدات كهرومغناطيسية مخصصة",
    "لم تثبت واجهة كهرومغناطيسية مؤهلة. أجهزة الراديو في الهاتف ليست مولدات تردد عشوائي.",
    "معلمات التحكم",
    "التردد (Hz)",
    "المدة (s)",
    "الأوامر غير متاحة قبل اعتماد الأجهزة والسلامة."
  ],
  "pt": [
    "Admissão",
    "Permissão de saída",
    "Dispositivo qualificado",
    "Limites aprovados",
    "Medição independente",
    "Equipamento EM dedicado",
    "Não foi estabelecida uma interface EM qualificada. Os rádios do telefone não são geradores de frequência arbitrária.",
    "Parâmetros de comando",
    "Frequência (Hz)",
    "Duração (s)",
    "Comandos indisponíveis até à aprovação do hardware e da segurança."
  ],
  "es": [
    "Admisión",
    "Permiso de salida",
    "Dispositivo cualificado",
    "Límites aprobados",
    "Medición independiente",
    "Equipo EM dedicado",
    "No se ha establecido una interfaz EM cualificada. Las radios del teléfono no son generadores de frecuencia arbitraria.",
    "Parámetros de control",
    "Frecuencia (Hz)",
    "Duración (s)",
    "Comandos no disponibles hasta la aprobación del hardware y la seguridad."
  ],
  "hr": [
    "Odobrenje",
    "Dozvola izlaza",
    "Kvalificirani uređaj",
    "Odobrene granice",
    "Neovisno mjerenje",
    "Namjenska EM oprema",
    "Nije utvrđeno kvalificirano EM sučelje. Radijski moduli telefona nisu proizvoljni generatori frekvencije.",
    "Parametri upravljanja",
    "Frekvencija (Hz)",
    "Trajanje (s)",
    "Naredbe nisu dostupne do odobrenja hardvera i sigurnosti."
  ],
  "it": [
    "Ammissione",
    "Autorizzazione di uscita",
    "Dispositivo qualificato",
    "Limiti approvati",
    "Misura indipendente",
    "Apparecchiatura EM dedicata",
    "Nessuna interfaccia EM qualificata è stata accertata. Le radio del telefono non sono generatori di frequenza arbitraria.",
    "Parametri di comando",
    "Frequenza (Hz)",
    "Durata (s)",
    "Comandi non disponibili prima della qualificazione hardware e di sicurezza."
  ],
  "zh-Hans": [
    "准入",
    "输出许可",
    "合格设备",
    "批准的限值",
    "独立测量",
    "专用电磁设备",
    "尚未确认合格的电磁接口。手机无线电不是任意频率发生器。",
    "控制参数",
    "频率 (Hz)",
    "时长 (s)",
    "硬件和安全准入前不可使用命令。"
  ],
  "ko": [
    "승인",
    "출력 허가",
    "적격 장치",
    "승인된 한계",
    "독립 측정",
    "전용 전자기 장비",
    "적격 전자기 인터페이스가 확인되지 않았습니다. 전화기의 무선 장치는 임의 주파수 발생기가 아닙니다.",
    "제어 매개변수",
    "주파수 (Hz)",
    "시간 (s)",
    "하드웨어 및 안전 승인 전에는 명령을 사용할 수 없습니다."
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
        if set(WORK)!=set(EXTRA) or any(len(v)!=len(WORK_KEYS) for v in WORK.values()):raise ValueError("WORK_LOCALE_COVERAGE")
        helper.KEYS+=DASH_KEYS+REFINE_KEYS+WORK_KEYS
        for lang in EXTRA:helper.STRINGS[lang]+=EXTRA[lang]+DASH[lang]+REFINE[lang]+WORK[lang]
        helper.resources(app)
        import plistlib
        info=plistlib.loads((app/"Info.plist").read_bytes())
        # Preserve the canonical App ID; this separate build is never installed by this script.
        if info["CFBundleIdentifier"]!="com.eddarsglobal.freqmed.companion":raise ValueError("BUNDLE_ID")
        info["CFBundleShortVersionString"]="0.5.1"
        (app/"Info.plist").write_bytes(plistlib.dumps(info))
        subprocess.run(["/usr/bin/plutil","-lint",str(app/"Info.plist")],check=True)
        (w/"AppleCapability.swift").write_bytes(parent)
        # Compile exact historical C contracts and the qualified R6.1 ABI for iPhoneOS.
        pins=[
            (R61,"generator/candidates/PREMIUM-DESIGN-01-R6/binding.h","a39b7338bcb60ad399e75681c6af1e1411ce4bc3"),
            (R61,"generator/candidates/PREMIUM-DESIGN-01-R6/binding.c","12f7dc4649be196b904228a44afac51fae833547"),
            (R61,"generator/candidates/BENCH-06-R3/interlock.h","2ddb1bfe3b0a1486ba518f2d7bbc05230d0f4262"),
            (R61,"generator/candidates/BENCH-06-R3/interlock.c","fd2fe91bbd20983965346fa2baaad3f4f58addf3"),
            (EM,"generator/candidates/GEN-EM-01/native/em_device_contract.h","d577e6c0f96fed003f767ee62ca74ff14e8ab69d"),
            (EM,"generator/candidates/GEN-EM-01/native/em_device_contract.c","f09603278215d960f9c7df5cc1aa812bffe0d365")]
        for ref,path,pin in pins:
            (w/pathlib.Path(path).name).write_bytes(historical(ref,path,pin))
        clang=dev/"Toolchains/XcodeDefault.xctoolchain/usr/bin/clang"
        objects=[]
        for name in ("binding","interlock","em_device_contract"):
            obj=w/(name+".o")
            subprocess.run([str(clang),"-target","arm64-apple-ios15.0","-isysroot",str(sdk),
                            "-std=c11","-Wall","-Wextra","-Werror","-pedantic","-O2",
                            "-I",str(w),"-c",str(w/(name+".c")),"-o",str(obj)],check=True,timeout=60)
            objects.append(str(obj))
        print("R62_C_SOURCE_PINS=6/6_PASS",flush=True)
        exe=app/"FREQMEDCompanion"
        subprocess.run([str(swift),"-target","arm64-apple-ios15.0","-sdk",str(sdk),
                        "-parse-as-library","-module-name","FREQMEDCompanion","-O",
                        "-module-cache-path",str(w/"cache"),"-Xlinker","-no_adhoc_codesign",
                        "-import-objc-header",str(w/"binding.h"),
                        str(w/"AppleCapability.swift"),str(ROOT/"Companion.swift"),*objects,"-o",str(exe)],check=True,timeout=180)
    if subprocess.check_output(["/usr/bin/lipo","-archs",str(exe)],text=True).strip()!="arm64":raise ValueError("ARCHITECTURE")
    symbols=subprocess.check_output(["/usr/bin/nm",str(exe)],text=True,timeout=30)
    for name in ("_fm_r61_acoustic_physical_allowed","_fm_r61_em_contract_status"):
        if not any(line.split()[-2:]==["T",name] for line in symbols.splitlines()):raise ValueError("BRIDGE_SYMBOL_MISSING "+name)
    print("R62_LINKED_BRIDGE_SYMBOLS=2/2_PASS",flush=True)
    commands=subprocess.check_output(["/usr/bin/otool","-l",str(exe)],text=True)
    if not re.search(r"(?m)^\s*platform\s+(?:IOS|iOS|2)\s*$",commands) or "LC_CODE_SIGNATURE" in commands:raise ValueError("PLATFORM_OR_SIGNATURE")
    if (app/"_CodeSignature").exists() or (app/"embedded.mobileprovision").exists():raise ValueError("SIGNATURE")
    report={"schema":"freqmed.premium-design-01-r62.build.v1","status":"PASS_UNSIGNED_ARM64_IPHONEOS",
            "source_blob":NEW,"r4_logic_preserved":True,"bundle_id":info["CFBundleIdentifier"],
            "files":{str(p.relative_to(app)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(app.rglob("*")) if p.is_file()},
            "languages":list(EXTRA),"localized_keys":44,"signed":False,"deployed":False,
            "native_policy_bridge_linked":True,"signal_runtime_linked":False,"native_ui_runtime":"NOT_TESTED","physical_admission":"HARD_DENIED","g2":"NOT_CERTIFIED","g3":"NOT_AUTHORIZED"}
    with (out/"BUILD_EVIDENCE.json").open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,sort_keys=True);f.write("\n")
    print("PREMIUM_BUILD=PASS_UNSIGNED_ARM64_IPHONEOS",flush=True)
    print("PREMIUM_NATIVE_VISUAL=NOT_TESTED",flush=True)
    print("PHYSICAL_ADMISSION=HARD_DENIED\nHISTORICAL_TESTS_REPEATED=NONE",flush=True)
if __name__=="__main__":main()
