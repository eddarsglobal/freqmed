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
    @State private var status: LocalizedStringKey = "status_idle"
    @State private var failed = false
    @State private var completed = false
    @AppStorage("freqmed.appearance.v1") private var appearance = "system"
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    private var preferredScheme: ColorScheme? {
        appearance == "light" ? .light : appearance == "dark" ? .dark : nil
    }
    private var accent: Color { Color(red: 0.10, green: 0.35, blue: 0.78) }
    private func feedback(_ key: LocalizedStringKey, error: Bool = false, done: Bool = false) {
        withAnimation(reduceMotion ? nil : .timingCurve(0.2, 0, 0, 1, duration: 0.24)) {
            status = key; failed = error; completed = done
        }
    }
    private func collect() {
        document = nil
        do {
            document = try CompanionEvidence.snapshot()
            feedback("status_ready", done: true)
        } catch { feedback("status_error", error: true) }
    }
    var body: some View {
        NavigationView {
            ScrollView {
                VStack(alignment: .leading, spacing: 20) {
                    HStack(alignment: .top) {
                        VStack(alignment: .leading, spacing: 5) {
                            Text("FREQMED").font(.system(.largeTitle, design: .rounded).weight(.bold))
                                .accessibilityAddTraits(.isHeader)
                            Text("subtitle").font(.subheadline).foregroundStyle(.secondary)
                        }
                        Spacer(minLength: 8)
                        Menu {
                            Picker("appearance", selection: $appearance) {
                                Text("appearance_system").tag("system")
                                Text("appearance_light").tag("light")
                                Text("appearance_dark").tag("dark")
                            }
                        } label: {
                            Image(systemName: "circle.lefthalf.filled")
                                .font(.title3.weight(.semibold))
                                .frame(width: 48, height: 48)
                                .background(Color(uiColor: .secondarySystemGroupedBackground), in: RoundedRectangle(cornerRadius: 16))
                        }
                        .accessibilityLabel(Text("appearance"))
                    }
                    VStack(alignment: .leading, spacing: 16) {
                        Image(systemName: "lock.shield")
                            .font(.system(size: 30, weight: .semibold))
                            .accessibilityHidden(true)
                        Text("physical_denied").font(.title2.bold()).accessibilityAddTraits(.isHeader)
                        Text("passive_notice").font(.body).fixedSize(horizontal: false, vertical: true)
                            .foregroundStyle(.white.opacity(0.90))
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding(24)
                    .foregroundStyle(.white)
                    .background(
                        LinearGradient(colors: [Color(red: 0.10, green: 0.17, blue: 0.30),
                                                Color(red: 0.12, green: 0.28, blue: 0.49)],
                                       startPoint: .topLeading, endPoint: .bottomTrailing),
                        in: RoundedRectangle(cornerRadius: 26)
                    )
                    VStack(alignment: .leading, spacing: 12) {
                        Button(action: collect) {
                            Label("collect", systemImage: "doc.text.magnifyingglass")
                                .font(.headline)
                                .frame(maxWidth: .infinity, minHeight: 48)
                        }
                        .buttonStyle(.borderedProminent)
                        .tint(accent)
                        .controlSize(.large)
                        Button { exporting = true } label: {
                            Label("export", systemImage: "square.and.arrow.up")
                                .font(.headline)
                                .frame(maxWidth: .infinity, minHeight: 48)
                        }
                        .buttonStyle(.bordered)
                        .controlSize(.large)
                        .disabled(document == nil)
                        Divider().accessibilityHidden(true)
                        Label(status, systemImage: failed ? "exclamationmark.circle" : completed ? "checkmark.circle" : "doc")
                            .font(.subheadline)
                            .foregroundStyle(failed ? Color(uiColor: .systemRed) : Color.primary)
                            .fixedSize(horizontal: false, vertical: true)
                            .accessibilityIdentifier("freqmed.report.status")
                    }
                    .padding(18)
                    .background(Color(uiColor: .secondarySystemGroupedBackground), in: RoundedRectangle(cornerRadius: 22))
                }
                .padding(20)
                .frame(maxWidth: 620, alignment: .leading)
                .frame(maxWidth: .infinity)
            }
            .background(Color(uiColor: .systemGroupedBackground))
            .navigationBarHidden(true)
        }
        .navigationViewStyle(.stack)
        .preferredColorScheme(preferredScheme)
        .fileExporter(isPresented: $exporting, document: document, contentType: .json,
                      defaultFilename: "FREQMED-Capability") { result in
            switch result {
            case .success: feedback("status_exported", done: true)
            case .failure: feedback("status_error", error: true)
            }
        }
    }
}
