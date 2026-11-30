// SPDX-License-Identifier: Apache-2.0
// iOS source candidate. No permission request, recording, activation or setters.
import Foundation
import UIKit
import AVFAudio

@MainActor
public enum FMAppleCapability {
    public static func metadataJSON() throws -> Data {
        let session = AVAudioSession.sharedInstance()
        let device = UIDevice.current
        let rates = session.sampleRate
        let ports = session.currentRoute.inputs.map { $0.portType.rawValue }
        let available = session.availableInputs?.map { $0.portType.rawValue } ?? []
        let profile: [String: Any] = [
            "schema": "freqmed.ios.passive-metadata.v1",
            "device_family": device.model,
            "ios_version": device.systemVersion,
            "session_category": session.category.rawValue,
            "session_mode": session.mode.rawValue,
            "reported_input_available": session.isInputAvailable,
            "reported_input_port_types": ports,
            "reported_available_port_types": available,
            "session_reported_rate_hz": rates.isFinite && rates > 0 ? rates as Any : NSNull(),
            "effective_rate_verified": false,
            "activation_requested": false,
            "microphone_access_requested": false,
            "samples_acquired": 0,
            "physical_admission": "HARD_DENIED"
        ]
        return try JSONSerialization.data(withJSONObject: profile, options: [.sortedKeys, .prettyPrinted])
    }
}
