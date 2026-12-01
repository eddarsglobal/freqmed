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

@MainActor
private struct CompanionView: View {
    @State private var document: EvidenceDocument?
    @State private var exporting = false
    @State private var status: LocalizedStringKey = "status_idle"
    var body: some View {
        NavigationView {
            ScrollView {
                VStack(alignment: .leading, spacing: 18) {
                    Text("FREQMED").font(.largeTitle.bold())
                    Text("subtitle").font(.headline).foregroundColor(.secondary)
                    Label("physical_denied", systemImage: "lock.shield").font(.headline)
                    Text("passive_notice").foregroundColor(.secondary)
                    Button {
                        document = nil
                        do { document = try CompanionEvidence.snapshot(); status = "status_ready" }
                        catch { status = "status_error" }
                    } label: { Label("collect", systemImage: "doc.text.magnifyingglass") }
                    .buttonStyle(.borderedProminent)
                    Button { exporting = true } label: { Label("export", systemImage: "square.and.arrow.up") }
                        .buttonStyle(.bordered).disabled(document == nil)
                    Text(status).font(.footnote)
                }.padding(24).frame(maxWidth: 560, alignment: .leading)
            }.navigationBarTitleDisplayMode(.inline)
        }.navigationViewStyle(.stack)
        .fileExporter(isPresented: $exporting, document: document, contentType: .json,
                      defaultFilename: "FREQMED-Capability") { result in
            switch result {
            case .success: status = "status_exported"
            case .failure: status = "status_error"
            }
        }
    }
}
