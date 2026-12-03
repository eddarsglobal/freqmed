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
NEW="b366ff82ea1a21c1b0766b49d5fb404856ca395c"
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
        info["CFBundleShortVersionString"]="0.5.3"
        (app/"Info.plist").write_bytes(plistlib.dumps(info))
        subprocess.run(["/usr/bin/plutil","-lint",str(app/"Info.plist")],check=True)
        (w/"AppleCapability.swift").write_bytes(parent)
        # Reuse the full pinned portable BENCH-07-R2 dependency graph.
        pins=[["54fd4e6cd4a8106da12bb57fa8208ce569a4185b","generator/candidates/GEN-R66/native/generator.h","9839f4390d9f17560cf6ef2447501a314f335773"],["54fd4e6cd4a8106da12bb57fa8208ce569a4185b","generator/candidates/GEN-R66/native/generator_core.c","80f35f7ec323a658699929a717d6d16ef74a3144"],["54fd4e6cd4a8106da12bb57fa8208ce569a4185b","generator/candidates/GEN-R66/native/output_hard_denied.c","715b0981fb961b180df9e9dcf508a7608a224270"],["0412c0fbe2b54298a3b1dd346c78d3b56dda0e63","generator/candidates/GEN-EM-01/native/em_device_contract.h","d577e6c0f96fed003f767ee62ca74ff14e8ab69d"],["0412c0fbe2b54298a3b1dd346c78d3b56dda0e63","generator/candidates/GEN-EM-01/native/em_device_contract.c","f09603278215d960f9c7df5cc1aa812bffe0d365"],["d4ae3fa35412595a194c5f7c323cefb169722d19","generator/candidates/GEN-INTEGRATION-01/integration.h","490b09c4acb96ac9e857a6a55324c28c91c14f1f"],["d4ae3fa35412595a194c5f7c323cefb169722d19","generator/candidates/GEN-INTEGRATION-01/integration.c","c7fc2c90ea4b64aa5a5c9f25e0b202991b01b627"],["1bd0fe8c8a07ca64301ee89e1d26b46a33d554a3","generator/candidates/GEN-INTEGRATION-02/session.h","2376cab6bda0afb65da3d26e463c3cefba5f039b"],["1bd0fe8c8a07ca64301ee89e1d26b46a33d554a3","generator/candidates/GEN-INTEGRATION-02/session.c","b674b1ba9b5baad7eed8f083efda1726d81ec6d9"],["1bd0fe8c8a07ca64301ee89e1d26b46a33d554a3","generator/candidates/GEN-INTEGRATION-02/session_clock.h","0bd6de2e64d51f46e9d705548f5b73f3d4f6691b"],["1bd0fe8c8a07ca64301ee89e1d26b46a33d554a3","generator/candidates/GEN-INTEGRATION-02/session_clock.c","2ff29e1b367fa7fe0982f9af58c9b233d0945230"],["f20aa44d921c5455cd015eddb1bcde05549843a0","generator/candidates/GEN-PLATFORM-03/binding.h","f0c2cf430d59a46ffdf09938c86fea375d0a87f0"],["f20aa44d921c5455cd015eddb1bcde05549843a0","generator/candidates/GEN-PLATFORM-03/binding.c","6c5194155ac8f6beaa782d0930b141bde6bdfa51"],["6da9688f384beb020fd7f311ce96dc29330de5db","generator/candidates/GEN-PLATFORM-04/monitor.h","ceebd9f876ba54788754c6b14b2bfdf5b288dedc"],["6da9688f384beb020fd7f311ce96dc29330de5db","generator/candidates/GEN-PLATFORM-04/monitor.c","3874ef72b7a597db14489c7cc384c7965dc00667"],["19800411015599ab98c9b854024c0a125a4c7a4e","generator/candidates/GEN-PLATFORM-05/recovery.h","13dfea669ce0a4409914b419521b2d704492aaf9"],["19800411015599ab98c9b854024c0a125a4c7a4e","generator/candidates/GEN-PLATFORM-05/recovery.c","42707299d531619b07ca1dba0288b5a41c1aaa54"],["ef22815a739db53288d72890d6a3d217eb26417c","generator/candidates/GEN-PLATFORM-07/readiness.h","6cf37fdf6c67c53779215e2efac89ceda386050a"],["ef22815a739db53288d72890d6a3d217eb26417c","generator/candidates/GEN-PLATFORM-07/readiness.c","f35962888553f03a8f3d193661ea5b5d2402ff8e"],["8a1b5ce4bc653c725bfe473dea7301a934907dff","generator/candidates/GEN-PLATFORM-08/assembly.h","5fd071fe53c737bd1a8b744d6defcf0e9dfdbc14"],["8a1b5ce4bc653c725bfe473dea7301a934907dff","generator/candidates/GEN-PLATFORM-08/assembly.c","f508b864970512cdbc232bf831f222aa3cfe4fe1"],["ca86bb06b9f424716d277d4fa4a4998970062de6","generator/candidates/GEN-PLATFORM-09/digital_signal.h","1c087aa661a238d0c69e592d47a6cea8dcc1d07e"],["ca86bb06b9f424716d277d4fa4a4998970062de6","generator/candidates/GEN-PLATFORM-09/digital_signal.c","5239fc6f204fef96f84e09dee35ea74918f80d0c"],["5f78e64bb6824ca03f7ae01cee718b35a26c0385","generator/candidates/BENCH-03/lifecycle.h","73a5b79606aada3e76b66e12c4c04142a92ac4b3"],["5f78e64bb6824ca03f7ae01cee718b35a26c0385","generator/candidates/BENCH-03/lifecycle.c","c0214616a535f08f538da668c72b6b85f6fb0dc5"],["d9ba65bc0a4d5ef02838384242f78a11503511a0","generator/candidates/BENCH-04/transport.h","36b5fc865b218ce10940a30c0510ca9a47562a11"],["d9ba65bc0a4d5ef02838384242f78a11503511a0","generator/candidates/BENCH-04/transport.c","dfc9bbfb010e09e7413c1a42e87282d335e1bf33"],["732ef2a86a4ac85ad2fac4656f295fee27b131bc","generator/candidates/BENCH-05/rt_queue.h","317646f92999e87239e54d6133f3563c862ac184"],["732ef2a86a4ac85ad2fac4656f295fee27b131bc","generator/candidates/BENCH-05/rt_queue.c","660672233fd4127a5acb0368e3a83308d226eb7b"],["435bfb1d6bd682eeb179c90cfdb23456f595e0ec","generator/candidates/BENCH-06-R2/output_resource.h","cdbac4fd679830004794cc2de5630c12930b0c14"],["435bfb1d6bd682eeb179c90cfdb23456f595e0ec","generator/candidates/BENCH-06-R2/output_resource.c","e0e7fd1d5b310048ca6a7e25a0063cbdf26d1817"],["0652ad4a6ac93a0bc6f0ec4c52f05a038bf79b90","generator/candidates/BENCH-06-R3/interlock.h","2ddb1bfe3b0a1486ba518f2d7bbc05230d0f4262"],["0652ad4a6ac93a0bc6f0ec4c52f05a038bf79b90","generator/candidates/BENCH-06-R3/interlock.c","fd2fe91bbd20983965346fa2baaad3f4f58addf3"],["f1a3bcd2d1356b5414dca1cc987b9e05be0a725e","generator/candidates/BENCH-07/duplex.h","9c342b4826091d5e562cdbaaf00ac87edac9ac65"],["f1a3bcd2d1356b5414dca1cc987b9e05be0a725e","generator/candidates/BENCH-07/duplex.c","a3665f0a472c00e0fc98ec923e3909d9f02adb43"],["6069efadfc1849b1ef2b1654edded4cc6028f116","generator/candidates/BENCH-07-R2/runtime.h","a4c4dde59c2fbd6c95ff956a0fcba134674802fd"],["6069efadfc1849b1ef2b1654edded4cc6028f116","generator/candidates/BENCH-07-R2/runtime.c","1892f3ccb17c149202be172ca96680ac139d1679"]]
        names=set()
        for ref,path,pin in pins:
            name=pathlib.Path(path).name
            if name in names:raise ValueError("DUPLICATE_SOURCE "+name)
            names.add(name)
            (w/name).write_bytes(historical(ref,path,pin))
        # R6.1 policy bridge has a historical filename collision with GEN-PLATFORM-03.
        policy=historical(R61,"generator/candidates/PREMIUM-DESIGN-01-R6/binding.c","12f7dc4649be196b904228a44afac51fae833547")
        policy_header=historical(R61,"generator/candidates/PREMIUM-DESIGN-01-R6/binding.h","a39b7338bcb60ad399e75681c6af1e1411ce4bc3")
        p=w/"policy";p.mkdir()
        (p/"binding.c").write_bytes(policy);(p/"binding.h").write_bytes(policy_header)
        (w/"r63_bridge.h").write_bytes(verify((ROOT/"r63_bridge.h").read_bytes(),"ce8bf85824c416c8385967a2cd1b4a2f9a1ef860"))
        (w/"r63_bridge.c").write_bytes(verify((ROOT/"r63_bridge.c").read_bytes(),"217b25d1f9c86cea8b098a410d4ef80370589a0f"))
        clang=dev/"Toolchains/XcodeDefault.xctoolchain/usr/bin/clang"
        objects=[]
        sources=sorted(w.glob("*.c"))+[p/"binding.c"]
        for index,src in enumerate(sources):
            obj=w/("unit%d.o"%index)
            subprocess.run([str(clang),"-target","arm64-apple-ios15.0","-isysroot",str(sdk),
                            "-std=c11","-Wall","-Wextra","-Werror","-pedantic","-O2",
                            "-I",str(w),"-c",str(src),"-o",str(obj)],check=True,timeout=60)
            objects.append(str(obj))
        print("R63_HISTORICAL_SOURCE_PINS=%d/%d_PASS"%(len(pins)+2,len(pins)+2),flush=True)
        exe=app/"FREQMEDCompanion"
        subprocess.run([str(swift),"-target","arm64-apple-ios15.0","-sdk",str(sdk),
                        "-parse-as-library","-module-name","FREQMEDCompanion","-O",
                        "-module-cache-path",str(w/"cache"),"-Xlinker","-no_adhoc_codesign",
                        "-import-objc-header",str(w/"r63_bridge.h"),
                        str(w/"AppleCapability.swift"),str(ROOT/"Companion.swift"),*objects,"-o",str(exe)],check=True,timeout=180)
    if subprocess.check_output(["/usr/bin/lipo","-archs",str(exe)],text=True).strip()!="arm64":raise ValueError("ARCHITECTURE")
    symbols=subprocess.check_output(["/usr/bin/nm",str(exe)],text=True,timeout=30)
    for name in ("_fm_r61_acoustic_physical_allowed","_fm_r61_em_contract_status","_fm_r63_missing_profile_refused","_fm_private_create","_fm_private_destroy","_fm_private_generate","_fm_private_accept","_fm_private_stop","_fm_private_receipt","_fm_r64_admission_checks"):
        if not any(line.split()[-2:]==["T",name] for line in symbols.splitlines()):raise ValueError("BRIDGE_SYMBOL_MISSING "+name)
    print("R64_LINKED_SYMBOLS=10/10_PASS",flush=True)
    commands=subprocess.check_output(["/usr/bin/otool","-l",str(exe)],text=True)
    if not re.search(r"(?m)^\s*platform\s+(?:IOS|iOS|2)\s*$",commands) or "LC_CODE_SIGNATURE" in commands:raise ValueError("PLATFORM_OR_SIGNATURE")
    if (app/"_CodeSignature").exists() or (app/"embedded.mobileprovision").exists():raise ValueError("SIGNATURE")
    report={"schema":"freqmed.premium-design-01-r64.build.v1","status":"PASS_UNSIGNED_ARM64_IPHONEOS",
            "source_blob":NEW,"r4_logic_preserved":True,"bundle_id":info["CFBundleIdentifier"],
            "files":{str(p.relative_to(app)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(app.rglob("*")) if p.is_file()},
            "languages":list(EXTRA),"localized_keys":44,"signed":False,"deployed":False,
            "native_policy_bridge_linked":True,"signal_runtime_linked":True,"signal_runtime_execution":"NOT_TESTED","profile_admission":"NEGATIVE_ADMISSION_EXPORT_PENDING_DEVICE","native_ui_runtime":"NOT_TESTED","physical_admission":"HARD_DENIED","g2":"NOT_CERTIFIED","g3":"NOT_AUTHORIZED"}
    with (out/"BUILD_EVIDENCE.json").open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,sort_keys=True);f.write("\n")
    print("PREMIUM_BUILD=PASS_UNSIGNED_ARM64_IPHONEOS",flush=True)
    print("PREMIUM_NATIVE_VISUAL=NOT_TESTED",flush=True)
    print("PHYSICAL_ADMISSION=HARD_DENIED\nHISTORICAL_TESTS_REPEATED=NONE",flush=True)
if __name__=="__main__":main()
