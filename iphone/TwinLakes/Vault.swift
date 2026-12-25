import Foundation

/// Keeps the catches, their daily backups and the pictures on this phone.
final class Vault {
    static var shared = Vault(root: FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent("TwinLakes"))
    private let fm = FileManager.default
    private let log: URL, backups: URL, photos: URL

    init(root: URL) {
        log = root.appendingPathComponent("log.json")
        backups = root.appendingPathComponent("backups")
        photos = root.appendingPathComponent("photos")
        for d in [backups, photos] { try? fm.createDirectory(at: d, withIntermediateDirectories: true) }
    }

    private func good(_ d: Data) -> Bool {
        ((try? JSONSerialization.jsonObject(with: d)) as? [String: Any])?["trips"] is [Any]
    }

    /// Newest first.
    func backupFiles() -> [URL] {
        ((try? fm.contentsOfDirectory(at: backups, includingPropertiesForKeys: nil)) ?? [])
            .filter { $0.lastPathComponent.hasPrefix("day-") }
            .sorted { $0.lastPathComponent > $1.lastPathComponent }
    }

    /// The saved log. If it is damaged, set it aside and use the newest good backup.
    func load() -> String? {
        if let d = try? Data(contentsOf: log) {
            if good(d) { return String(decoding: d, as: UTF8.self) }
            try? fm.moveItem(at: log, to: backups.appendingPathComponent("damaged-\(Int(Date().timeIntervalSince1970)).json"))
        }
        for b in backupFiles() {
            if let d = try? Data(contentsOf: b), good(d) { return String(decoding: d, as: UTF8.self) }
        }
        return nil
    }

    /// Before the first save of each day, keep a copy of how things stood. Two weeks of copies are kept.
    func save(_ text: String, now: Date = Date()) throws {
        let d = Data(text.utf8)
        guard good(d) else { throw CocoaError(.fileWriteUnknown) }
        let c = Calendar.current.dateComponents([.year, .month, .day], from: now)
        let copy = backups.appendingPathComponent(String(format: "day-%04d-%02d-%02d.json", c.year!, c.month!, c.day!))
        if !fm.fileExists(atPath: copy.path), let old = try? Data(contentsOf: log), good(old) {
            try? old.write(to: copy, options: .atomic)
            for extra in backupFiles().dropFirst(14) { try? fm.removeItem(at: extra) }
        }
        try d.write(to: log, options: .atomic)
    }

    private func photo(_ key: String) -> URL? {
        key.range(of: #"^p\d+(\.\d+)?$"#, options: .regularExpression) == nil ? nil : photos.appendingPathComponent(key + ".jpg")
    }
    func putPhoto(_ key: String, _ d: Data) throws {
        guard let u = photo(key) else { throw CocoaError(.fileWriteInvalidFileName) }
        try d.write(to: u, options: .atomic)
    }
    func getPhoto(_ key: String) -> Data? { photo(key).flatMap { try? Data(contentsOf: $0) } }
    func dropPhoto(_ key: String) { if let u = photo(key) { try? fm.removeItem(at: u) } }
}
