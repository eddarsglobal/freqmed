// SPDX-License-Identifier: Apache-2.0
import SwiftUI
import UniformTypeIdentifiers
import CryptoKit
import Foundation
import Darwin

struct EvidenceDocument: FileDocument {
    static var readableContentTypes: [UTType] { [.json] }
    let data: Data
    init(data: Data) { self.data = data }
    init(configuration: ReadConfiguration) throws {
        guard let data = configuration.file.regularFileContents else { throw CocoaError(.fileReadCorruptFile) }
        self.data = data
    }
    func fileWrapper(configuration: WriteConfiguration) throws -> FileWrapper {
        FileWrapper(regularFileWithContents: data)
    }
}

@MainActor
private enum CompanionEvidence {
    static func instanceID() -> String {
        let key = "freqmed.companion.instance.v1"
        let defaults = UserDefaults.standard
        if let value = defaults.string(forKey: key), let id = UUID(uuidString: value) {
            return id.uuidString.lowercased()
        }
        let value = UUID().uuidString.lowercased()
        defaults.set(value, forKey: key)
        return value
    }
    static func hardwareModel() throws -> String {
        var info = utsname()
        guard uname(&info) == 0 else { throw CocoaError(.fileReadUnknown) }
        let value = withUnsafeBytes(of: &info.machine) {
            String(decoding: $0.prefix(while: { $0 != 0 }), as: UTF8.self)
        }
        guard value.hasPrefix("iPhone"), !value.isEmpty else { throw CocoaError(.featureUnsupported) }
        return value
    }
    static func snapshot() throws -> EvidenceDocument {
        let profile = try FMAppleCapability.metadataJSON()
        let model = try hardwareModel()
        let payload: [String: Any] = [
            "schema": "freqmed.ios.companion.payload.v1",
            "instance_id": instanceID(),
            "snapshot_id": UUID().uuidString.lowercased(),
            "captured_at": ISO8601DateFormatter().string(from: Date()),
            "hardware_model": model,
            "metadata": try JSONSerialization.jsonObject(with: profile),
            "physical_identity_binding": "NOT_VERIFIED",
            "physical_admission": "HARD_DENIED"
        ]
        let bytes = try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
        let digest = SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
        let envelope = try JSONSerialization.data(withJSONObject: [
            "schema": "freqmed.ios.companion.envelope.v1",
            "payload_base64": bytes.base64EncodedString(),
            "sha256": digest
        ], options: [.sortedKeys, .prettyPrinted])
        return EvidenceDocument(data: envelope)
    }
}

@main
@MainActor
struct FreqmedCompanion: App {
    var body: some Scene { WindowGroup { CompanionView() } }
}

import UIKit

// Presentation only; CompanionEvidence and the R4 export format above are unchanged.
@MainActor
private struct CompanionView: View {
    @State private var document: EvidenceDocument?
    @State private var exporting = false
    @State private var status = "status_idle"
    @State private var failed = false
    @State private var completed = false
    @State private var tab = 0
    @State private var workspace: String?
    @State private var initialCollectionDone = false
    @AppStorage("freqmed.appearance.v1") private var appearance = "system"
    @AppStorage("freqmed.language.v1") private var language = "en"
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.dynamicTypeSize) private var dynamicTypeSize
    @Environment(\.colorScheme) private var colorScheme

    private let languages = ["en","fr","de","ar","pt","es","hr","it","zh-Hans","ko"]
    private let names = ["English","Français","Deutsch","العربية","Português","Español","Hrvatski","Italiano","简体中文","한국어"]
    private var selectedLanguage: String { languages.contains(language) ? language : "en" }
    private var strings: Bundle {
        Bundle.main.path(forResource: selectedLanguage, ofType: "lproj").flatMap { Bundle(path: $0) } ?? .main
    }
    private func tr(_ key: String) -> String {
        strings.localizedString(forKey: key, value: nil, table: nil)
    }
    private var preferredScheme: ColorScheme? {
        appearance == "light" ? .light : appearance == "dark" ? .dark : nil
    }
    private var accent: Color { Color(red: 0.10, green: 0.35, blue: 0.78) }
    private var rate: String? { (metadata["session_reported_rate_hz"] as? NSNumber).map { $0.stringValue + " Hz" } }
    private var version: String { Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? tr("not_verified") }
    private var portSummary: String? {
        guard let ports = metadata["reported_available_port_types"] as? [String] else { return nil }
        return ports.isEmpty ? tr("none_reported") : ports.joined(separator: ", ")
    }

    // Display only fields from the actual exported passive snapshot.
    private var payload: [String: Any]? {
        guard let data = document?.data,
              let envelope = (try? JSONSerialization.jsonObject(with: data)) as? [String: Any],
              let encoded = envelope["payload_base64"] as? String,
              let bytes = Data(base64Encoded: encoded),
              let digest = envelope["sha256"] as? String,
              SHA256.hash(data: bytes).map({ String(format: "%02x", $0) }).joined() == digest,
              let object = (try? JSONSerialization.jsonObject(with: bytes)) as? [String: Any],
              object["physical_admission"] as? String == "HARD_DENIED"
        else { return nil }
        return object
    }
    private var metadata: [String: Any] { payload?["metadata"] as? [String: Any] ?? [:] }
    private func feedback(_ key: String, error: Bool = false, done: Bool = false) {
        withAnimation(reduceMotion ? nil : .easeInOut(duration: 0.2)) {
            status = key; failed = error; completed = done
        }
    }
    // Persist only application-owned evidence; no physical access or new permission.
    private func persistQualification(_ data: Data) throws {
        let root = try FileManager.default.url(for: .applicationSupportDirectory,
                                               in: .userDomainMask,
                                               appropriateFor: nil, create: true)
        let directory = root.appendingPathComponent("FREQMED", isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        try data.write(to: directory.appendingPathComponent("runtime-admission.json"), options: .atomic)
    }
    private func collect() {
        document = nil
        do {
            // Invalidate any previous success before running the native checks.
            let pending = try JSONSerialization.data(withJSONObject: [
                "schema": "freqmed.runtime.admission.pending.v1",
                "process_id": Int(getpid())
            ], options: [.sortedKeys])
            try persistQualification(pending)
            let original = try CompanionEvidence.snapshot()
            let mask = fm_r64_admission_checks()
            guard mask == 15 else { throw CocoaError(.fileReadCorruptFile) }
            guard let envelope = try JSONSerialization.jsonObject(with: original.data) as? [String: Any],
                  let encoded = envelope["payload_base64"] as? String,
                  let bytes = Data(base64Encoded: encoded),
                  var object = try JSONSerialization.jsonObject(with: bytes) as? [String: Any]
            else { throw CocoaError(.fileReadCorruptFile) }
            object["runtime_admission"] = [
                "schema": "freqmed.runtime.admission.v1",
                "observed_mask": mask,
                "missing_profile_refused": (mask & 1) != 0,
                "null_receipt_counters_zero": (mask & 2) != 0,
                "acoustic_policy_denied": (mask & 4) != 0,
                "em_contract_missing": (mask & 8) != 0,
                "positive_session_executed": false,
                "physical_measurement": false
            ] as [String: Any]
            object["runtime_evidence"] = [
                "schema": "freqmed.runtime.usb-evidence.v1",
                "app_version": Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "",
                "process_id": Int(getpid())
            ]
            let updated = try JSONSerialization.data(withJSONObject: object, options: [.sortedKeys])
            let digest = SHA256.hash(data: updated).map { String(format: "%02x", $0) }.joined()
            document = EvidenceDocument(data: try JSONSerialization.data(withJSONObject: [
                "schema": "freqmed.ios.companion.envelope.v1",
                "payload_base64": updated.base64EncodedString(),
                "sha256": digest
            ], options: [.sortedKeys, .prettyPrinted]))
            guard payload != nil, let evidence = document?.data else {
                document = nil; feedback("status_error", error: true); return
            }
            try persistQualification(evidence)
            feedback("status_ready", done: true)
        } catch { document = nil; feedback("status_error", error: true) }
    }
    private func panel<Content: View>(@ViewBuilder content: () -> Content) -> some View {
        VStack(alignment: .leading, spacing: 12, content: content)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(14)
            .background(Color(uiColor: .secondarySystemGroupedBackground), in: RoundedRectangle(cornerRadius: 18))
            .overlay(RoundedRectangle(cornerRadius: 18).strokeBorder(Color.primary.opacity(0.08), lineWidth: 1))
    }
    private func module(_ title: String, symbol: String, tint: Color) -> some View {
        panel {
            Image(systemName: symbol).font(.title2.weight(.semibold))
                .foregroundStyle(tint).frame(width: 42, height: 42)
                .background(tint.opacity(0.12), in: RoundedRectangle(cornerRadius: 12))
                .accessibilityHidden(true)
            Text(tr(title)).font(.headline).fixedSize(horizontal: false, vertical: true)
            Label(tr("not_authorized"), systemImage: "lock").font(.footnote).foregroundStyle(.secondary)
                .fixedSize(horizontal: false, vertical: true)
            Image(systemName: "chevron.forward").font(.caption).foregroundStyle(.secondary).accessibilityHidden(true)
        }
    }
    private func field(_ key: String, _ value: String?) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(tr(key)).font(.caption).foregroundStyle(.secondary)
            Text(value ?? tr("not_verified")).font(.body.weight(.medium)).monospacedDigit()
                .textSelection(.enabled)
        }.accessibilityElement(children: .combine)
    }
    private var safety: some View {
        Label(tr("physical_denied"), systemImage: "lock.shield")
            .font(.subheadline.weight(.semibold))
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(10)
            .foregroundStyle(.primary)
            .background(Color(uiColor: .secondarySystemGroupedBackground), in: RoundedRectangle(cornerRadius: 12))
            .overlay(RoundedRectangle(cornerRadius: 12).strokeBorder(accent.opacity(0.55), lineWidth: 1))
            .accessibilityAddTraits(.isHeader)
    }
    private func page<Content: View>(_ title: String, @ViewBuilder content: () -> Content) -> some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 14) {
                Text(tr(title)).font(.title2.bold()).accessibilityAddTraits(.isHeader)
                content()
            }.padding(16).frame(maxWidth: 680).frame(maxWidth: .infinity)
        }.background(Color(uiColor: .systemGroupedBackground))
    }
    private var dashboard: some View {
        page("dashboard") {
            Text(tr("passive_notice")).font(.footnote).foregroundStyle(.secondary)
            LazyVGrid(columns: [GridItem(.adaptive(minimum: dynamicTypeSize.isAccessibilitySize ? 280 : 145), spacing: 10)], spacing: 10) {
                Button { workspace = "acoustic" } label: {
                    module("acoustic", symbol: "waveform", tint: colorScheme == .dark ? .cyan : accent)
                }.buttonStyle(.plain)
                Button { workspace = "electromagnetic" } label: {
                    module("electromagnetic", symbol: "antenna.radiowaves.left.and.right", tint: .purple)
                }.buttonStyle(.plain)
            }
            Text(tr("hardware")).font(.headline).accessibilityAddTraits(.isHeader)
            panel {
                field("device_model", payload?["hardware_model"] as? String)
                Divider()
                field("reported_rate", rate)
                field("samples", (metadata["samples_acquired"] as? NSNumber)?.stringValue)
                Text(tr("effective_rate") + ": " + tr("not_verified")).font(.caption).foregroundStyle(.secondary)
            }
            Label(tr(status), systemImage: failed ? "exclamationmark.circle" : completed ? "checkmark.circle" : "doc")
                .font(.footnote)
            if payload == nil {
                Button(action: collect) { Label(tr("collect"), systemImage: "arrow.clockwise") }
                    .buttonStyle(.bordered)
            }
        }
    }
    // The pinned native policy ABI is read-only. Unexpected results remain unverified.
    private func nativePolicy(_ kind: String) -> String {
        if kind == "acoustic" {
            return tr(fm_r61_acoustic_physical_allowed() == 0 ? "not_authorized" : "not_verified")
        }
        if kind == "electromagnetic" {
            return tr(fm_r61_em_contract_status() == -1 ? "not_authorized" : "not_verified")
        }
        return tr("not_verified")
    }
    private func instrument(_ kind: String) -> some View {
        page(kind) {
            safety
            Text(tr("passive_notice")).font(.footnote).foregroundStyle(.secondary)
            panel {
                Label(tr("admission"), systemImage: "lock.shield").font(.headline)
                field("output_permission", nativePolicy(kind))
                if kind == "acoustic" {
                    field("qualified_device", fm_r63_missing_profile_refused() == 1 ? tr("not_verified") : tr("status_error"))
                } else {
                    field("qualified_device", tr("not_verified"))
                }
                field("approved_limits", tr("not_verified"))
                field("independent_measurement", tr("not_verified"))
            }
            if kind == "acoustic" {
                panel {
                    Label(tr("hardware"), systemImage: "cpu").font(.headline)
                    field("device_model", payload?["hardware_model"] as? String)
                    field("available_ports", portSummary)
                    field("reported_rate", rate)
                    field("effective_rate", nil)
                    field("samples", (metadata["samples_acquired"] as? NSNumber)?.stringValue)
                }
            } else {
                panel {
                    Label(tr("dedicated_em"), systemImage: "antenna.radiowaves.left.and.right").font(.headline)
                    Text(tr("em_boundary")).font(.subheadline)
                }
            }
            panel {
                Label(tr("command_parameters"), systemImage: "slider.horizontal.3").font(.headline)
                field("frequency_hz", nil)
                field("duration_seconds", nil)
                Text(tr("command_unavailable")).font(.footnote).foregroundStyle(.secondary)
            }
            Button { workspace = nil; tab = 2 } label: {
                Label(tr("reports"), systemImage: "doc.text").frame(maxWidth: .infinity, minHeight: 44)
            }.buttonStyle(.bordered)
            Button { workspace = nil } label: {
                Label(tr("dashboard"), systemImage: "chevron.backward").frame(maxWidth: .infinity, minHeight: 44)
            }.buttonStyle(.bordered)
        }
    }
    private var hardware: some View {
        page("hardware") {
            panel {
                field("device_model", payload?["hardware_model"] as? String)
                Divider()
                field("system_version", metadata["ios_version"] as? String)
                Divider()
                field("reported_rate", rate)
                field("effective_rate", nil)
                Divider()
                field("available_ports", portSummary)
                field("samples", (metadata["samples_acquired"] as? NSNumber)?.stringValue)
                Text(tr("passive_notice")).font(.footnote).foregroundStyle(.secondary)
            }
            Button(action: collect) {
                Label(tr("collect"), systemImage: "doc.text.magnifyingglass").frame(maxWidth: .infinity, minHeight: 44)
            }.buttonStyle(.borderedProminent).tint(accent)
            Label(tr(status), systemImage: failed ? "exclamationmark.circle" : completed ? "checkmark.circle" : "doc")
                .font(.subheadline)
        }
    }
    private var reports: some View {
        page("reports") {
            panel {
                Label(tr(status), systemImage: failed ? "exclamationmark.circle" : completed ? "checkmark.circle" : "doc")
                    .accessibilityIdentifier("freqmed.report.status")
                field("captured_at", payload?["captured_at"] as? String)
                field("integrity", payload == nil ? nil : tr("integrity_checked"))
                Button(action: collect) {
                    Label(tr("collect"), systemImage: "doc.text.magnifyingglass").frame(maxWidth: .infinity, minHeight: 44)
                }.buttonStyle(.borderedProminent).tint(accent)
                Button { exporting = true } label: {
                    Label(tr("export"), systemImage: "square.and.arrow.up").frame(maxWidth: .infinity, minHeight: 44)
                }.buttonStyle(.bordered).disabled(payload == nil)
            }
        }
    }
    private var settings: some View {
        page("settings") {
            panel {
                Text(tr("appearance")).font(.headline).accessibilityAddTraits(.isHeader)
                ForEach(["system", "light", "dark"], id: \.self) { mode in
                    Button { appearance = mode } label: {
                        HStack(spacing: 12) {
                            Image(systemName: mode == "system" ? "circle.lefthalf.filled" : mode == "light" ? "sun.max" : "moon.stars")
                                .frame(width: 28).accessibilityHidden(true)
                            Text(tr("appearance_" + mode)).foregroundStyle(.primary)
                            Spacer()
                            if appearance == mode { Image(systemName: "checkmark.circle.fill").foregroundStyle(accent) }
                        }.frame(minHeight: 44).contentShape(Rectangle())
                    }.buttonStyle(.plain)
                    .accessibilityAddTraits(appearance == mode ? .isSelected : [])
                }
            }
            panel {
                Text(tr("language")).font(.headline).accessibilityAddTraits(.isHeader)
                Picker(tr("language"), selection: $language) {
                    ForEach(languages.indices, id: \.self) { i in Text(names[i]).tag(languages[i]) }
                }.pickerStyle(.menu)
            }
            panel {
                field("version", version)
            }
        }
    }
    var body: some View {
        VStack(spacing: 0) {
            VStack(alignment: .leading, spacing: 8) {
                HStack {
                    Text("FREQMED").font(.system(.title2, design: .rounded).bold()).accessibilityAddTraits(.isHeader)
                    Spacer()
                    Text(version).font(.caption.monospacedDigit()).foregroundStyle(.secondary)
                }
                safety
            }.padding(.horizontal, 16).padding(.vertical, 8)
            TabView(selection: $tab) {
                Group {
                    if let kind = workspace { instrument(kind) } else { dashboard }
                }.tabItem { Label(tr("dashboard"), systemImage: "square.grid.2x2") }.tag(0)
                hardware.tabItem { Label(tr("hardware"), systemImage: "cpu") }.tag(1)
                reports.tabItem { Label(tr("reports"), systemImage: "doc.text") }.tag(2)
                settings.tabItem { Label(tr("settings"), systemImage: "gearshape") }.tag(3)
            }
        }
        .environment(\.locale, Locale(identifier: selectedLanguage))
        .environment(\.layoutDirection, selectedLanguage == "ar" ? .rightToLeft : .leftToRight)
        .preferredColorScheme(preferredScheme)
        .task {
            guard !initialCollectionDone else { return }
            initialCollectionDone = true
            if document == nil { collect() }
        }
        .fileExporter(isPresented: $exporting, document: document, contentType: .json,
                      defaultFilename: "FREQMED-Capability") { result in
            switch result {
            case .success: feedback("status_exported", done: true)
            case .failure: feedback("status_error", error: true)
            }
        }
    }
}
