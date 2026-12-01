#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a native unsigned iPhoneOS application, without deployment or audio access."""
import hashlib
import json
import pathlib
import plistlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent
PARENT = "cb1d87eac8bbfc99cbb4c0ffc2e47a6a970a187d"
OWN = {"Companion.swift":"7b4035709ac3d33e2dd0cc004dc1df345173565d",
       "evidence.py":"a7ea3ce8b08adfb60f092935a3d4ecc00b2a7ee3"}
PARENT_PIN = "90e2d17ac1ef7e802d936a8ff8085f5e6e307c87"
KEYS = ("subtitle","physical_denied","passive_notice","collect","export","status_idle",
        "status_ready","status_error","status_exported")
# Short UI strings, no translated machine-readable states.
STRINGS = {
    "en": ["iOS measurement companion","Physical access blocked","Passive metadata only. No recording or emission.","Read capabilities","Export report","No report collected.","Report ready. Export manually.","Operation failed.","Report exported."],
    "fr": ["Compagnon de mesure iOS","Accès physique bloqué","Métadonnées passives uniquement. Aucun enregistrement ni émission.","Lire les capacités","Exporter le rapport","Aucun rapport collecté.","Rapport prêt. Export manuel.","Échec de l’opération.","Rapport exporté."],
    "de": ["iOS-Messbegleiter","Physischer Zugriff gesperrt","Nur passive Metadaten. Keine Aufnahme oder Ausgabe.","Fähigkeiten lesen","Bericht exportieren","Kein Bericht erfasst.","Bericht bereit. Manuell exportieren.","Vorgang fehlgeschlagen.","Bericht exportiert."],
    "ar": ["رفيق القياس لنظام iOS","الوصول المادي محظور","بيانات وصفية سلبية فقط. لا تسجيل ولا إصدار.","قراءة الإمكانات","تصدير التقرير","لم يُجمع أي تقرير.","التقرير جاهز للتصدير اليدوي.","فشلت العملية.","تم تصدير التقرير."],
    "pt": ["Companheiro de medição iOS","Acesso físico bloqueado","Apenas metadados passivos. Sem gravação ou emissão.","Ler capacidades","Exportar relatório","Nenhum relatório recolhido.","Relatório pronto. Exportação manual.","Falha na operação.","Relatório exportado."],
    "es": ["Compañero de medición iOS","Acceso físico bloqueado","Solo metadatos pasivos. Sin grabación ni emisión.","Leer capacidades","Exportar informe","No se ha recogido ningún informe.","Informe listo. Exportación manual.","Error de operación.","Informe exportado."],
    "hr": ["Pratitelj mjerenja za iOS","Fizički pristup blokiran","Samo pasivni metapodaci. Bez snimanja ili emitiranja.","Očitaj mogućnosti","Izvezi izvješće","Nema prikupljenog izvješća.","Izvješće spremno. Ručni izvoz.","Operacija nije uspjela.","Izvješće izvezeno."],
    "it": ["Compagno di misurazione iOS","Accesso fisico bloccato","Solo metadati passivi. Nessuna registrazione o emissione.","Leggi capacità","Esporta rapporto","Nessun rapporto raccolto.","Rapporto pronto. Esportazione manuale.","Operazione non riuscita.","Rapporto esportato."],
    "zh-Hans": ["iOS 测量伴侣","物理访问已阻止","仅被动元数据。不录音、不发射。","读取能力","导出报告","尚未收集报告。","报告已就绪，请手动导出。","操作失败。","报告已导出。"],
    "ko": ["iOS 측정 도우미","물리적 접근 차단됨","수동 메타데이터만 사용합니다. 녹음 또는 방출 없음.","기능 읽기","보고서 내보내기","수집된 보고서 없음.","보고서 준비 완료. 수동으로 내보내세요.","작업 실패.","보고서를 내보냈습니다."]
}

def run(args, timeout=30):
    return subprocess.check_output(args, text=True, timeout=timeout)

def verify(data, expected):
    actual=hashlib.sha1(("blob %d"%len(data)).encode()+b"\0"+data).hexdigest()
    if actual!=expected:
        raise RuntimeError("SOURCE_BLOB_MISMATCH "+expected)
    return data

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def resources(app):
    info={
        "CFBundleIdentifier":"com.eddarsglobal.freqmed.companion",
        "CFBundleExecutable":"FREQMEDCompanion",
        "CFBundleName":"FREQMEDCompanion",
        "CFBundleDisplayName":"FREQMED",
        "CFBundlePackageType":"APPL",
        "CFBundleVersion":"1",
        "CFBundleShortVersionString":"0.1.0",
        "CFBundleInfoDictionaryVersion":"6.0",
        "CFBundleDevelopmentRegion":"en",
        "CFBundleLocalizations":list(STRINGS),
        "CFBundleSupportedPlatforms":["iPhoneOS"],
        "MinimumOSVersion":"15.0",
        "LSRequiresIPhoneOS":True,
        "UIDeviceFamily":[1],
        "UILaunchScreen":{},
        "UISupportedInterfaceOrientations":["UIInterfaceOrientationPortrait"],
        "UIApplicationSceneManifest":{"UIApplicationSupportsMultipleScenes":False}
    }
    privacy={"NSPrivacyTracking":False,"NSPrivacyTrackingDomains":[],"NSPrivacyCollectedDataTypes":[],
             "NSPrivacyAccessedAPITypes":[{"NSPrivacyAccessedAPIType":"NSPrivacyAccessedAPICategoryUserDefaults",
                                         "NSPrivacyAccessedAPITypeReasons":["CA92.1"]}]}
    (app/"Info.plist").write_bytes(plistlib.dumps(info))
    (app/"PrivacyInfo.xcprivacy").write_bytes(plistlib.dumps(privacy))
    if len(STRINGS)!=10 or any(len(v)!=len(KEYS) for v in STRINGS.values()):
        raise RuntimeError("LOCALIZATION_COVERAGE")
    for lang,values in STRINGS.items():
        folder=app/(lang+".lproj");folder.mkdir()
        (folder/"Localizable.strings").write_text(
            "".join(json.dumps(k,ensure_ascii=False)+" = "+json.dumps(v,ensure_ascii=False)+";\n"
                    for k,v in zip(KEYS,values)),encoding="utf-8")
        run(["/usr/bin/plutil","-lint",str(folder/"Localizable.strings")])
    for name in ("Info.plist","PrivacyInfo.xcprivacy"):
        run(["/usr/bin/plutil","-lint",str(app/name)])
    print("BENCH08_R4_LOCALIZATIONS=10/10 PASS",flush=True)

def main():
    if sys.platform!="darwin" or len(sys.argv)!=4:
        raise SystemExit("USAGE_MAC: qualify.py REPO R3_JSON OUTPUT_DIRECTORY")
    repo=pathlib.Path(sys.argv[1]).resolve(strict=True)
    prior=pathlib.Path(sys.argv[2]).resolve(strict=True)
    out=pathlib.Path(sys.argv[3]).resolve()
    if prior.stat().st_size>262144:
        raise ValueError("R3_REPORT_SIZE")
    r=json.loads(prior.read_text(encoding="utf-8"))
    required={"schema":"freqmed.bench08.r3.v1","host_model":"MacBookPro15,1",
              "baseline_capture_sha256":"dc17722b6daff6840ed8b3f7d5b9eebf6ad8645a555c5bcd10b97b27ea17c4d4",
              "r2_report_sha256":"f817e0f97042a664e8c156f2010a7d73b37c970fed136bde4a6324488477660d",
              "ios_sdk_typecheck":"PASS_SOURCE_ONLY","physical_admission":"HARD_DENIED",
              "g2":"NOT_CERTIFIED","g3":"NOT_AUTHORIZED"}
    if any(r.get(k)!=v for k,v in required.items()):
        raise ValueError("R3_EVIDENCE_MISMATCH")
    print("BENCH08_R4_R3_EVIDENCE_BINDING=PASS",flush=True)
    for name,pin in OWN.items():verify((ROOT/name).read_bytes(),pin)
    parent=verify(subprocess.check_output(["git","-C",str(repo),"show",PARENT+
                ":generator/candidates/BENCH-08-R3/AppleCapability.swift"],timeout=30),PARENT_PIN)
    print("BENCH08_R4_SOURCE_PINS=3/3 PASS",flush=True)
    subprocess.run([sys.executable,"-B",str(ROOT/"evidence.py"),"--self-test"],check=True,timeout=30)
    dev=pathlib.Path(run(["/usr/bin/xcode-select","-p"]).strip())
    sdk=dev/"Platforms/iPhoneOS.platform/Developer/SDKs/iPhoneOS.sdk"
    swift=dev/"Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc"
    if not sdk.is_dir() or not swift.is_file():
        raise RuntimeError("EXISTING_IPHONEOS_SDK_REQUIRED")
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    app=out/"FREQMEDCompanion.app";app.mkdir()
    resources(app)
    exe=app/"FREQMEDCompanion"
    with tempfile.TemporaryDirectory(prefix="freqmed_r4_build_") as tmp:
        work=pathlib.Path(tmp)
        (work/"AppleCapability.swift").write_bytes(parent)
        subprocess.run([str(swift),"-target","arm64-apple-ios15.0","-sdk",str(sdk),
                        "-parse-as-library","-module-name","FREQMEDCompanion","-O",
                        "-module-cache-path",str(work/"cache"),"-Xlinker","-no_adhoc_codesign",
                        str(work/"AppleCapability.swift"),str(ROOT/"Companion.swift"),
                        "-o",str(exe)],check=True,timeout=180)
    if run(["/usr/bin/lipo","-archs",str(exe)]).strip()!="arm64":
        raise RuntimeError("ARCHITECTURE")
    commands=run(["/usr/bin/otool","-l",str(exe)])
    if not re.search(r"(?m)^\s*platform\s+(?:IOS|iOS|2)\s*$",commands) or "LC_CODE_SIGNATURE" in commands:
        raise RuntimeError("PLATFORM_OR_SIGNATURE")
    if (app/"_CodeSignature").exists() or (app/"embedded.mobileprovision").exists():
        raise RuntimeError("UNEXPECTED_SIGNING")
    # Targeted source audit: not an exhaustive audit of the linked system frameworks.
    src=(ROOT/"Companion.swift").read_text(encoding="utf-8")+parent.decode("utf-8")
    if any(x in src for x in ("setActive(","setCategory(","requestRecordPermission","requestPermission(",
                              "installTap(","AVAudioRecorder","AVAudioEngine","AudioDeviceStart","URLSession","NWConnection")):
        raise RuntimeError("UNEXPECTED_ACTIVE_SOURCE")
    print("BENCH08_R4_BUILD=PASS_UNSIGNED_ARM64_IPHONEOS",flush=True)
    print("BENCH08_R4_TARGETED_SOURCE_AUDIT=PASS",flush=True)
    report={"schema":"freqmed.bench08.r4.build.v1","status":"PASS_UNSIGNED_ARM64_IPHONEOS",
            "source_parent":PARENT,"parent_blob":PARENT_PIN,"r3_report_sha256":sha(prior),
            "binary_sha256":sha(exe),"files":{str(p.relative_to(app)):sha(p) for p in sorted(app.rglob("*")) if p.is_file()},
            "localizations":list(STRINGS),"signed":False,"deployed":False,
            "native_runtime":"NOT_TESTED","device_binding":"NOT_VERIFIED",
            "physical_admission":"HARD_DENIED","g2":"NOT_CERTIFIED","g3":"NOT_AUTHORIZED"}
    with (out/"BUILD_EVIDENCE.json").open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False);f.write("\n")
    print("BENCH08_R4_REPORT="+json.dumps(report,sort_keys=True),flush=True)
    print("BENCH08_R4_DEVICE_BINDING=NOT_VERIFIED\nBENCH08_R4_PHYSICAL_ADMISSION=HARD_DENIED",flush=True)
    print("HISTORICAL_TESTS_REPEATED=NONE",flush=True)
    return 0
if __name__=="__main__":
    raise SystemExit(main())
