// Runs the real app code in a window on the Mac with the internet blocked. Start it with test/run.sh.
import CoreLocation
import SwiftUI
import WebKit

final class FakeGPS: Locator {
    static var on = false
    override func start() { FakeGPS.on = true }
    override func stop() { FakeGPS.on = false }
    override func screenOff() { print("screen off, keep GPS going:", keepGoing) }
    override func screenOn() {}
}
@main struct HarnessApp: App {
    init() {
        setvbuf(stdout, nil, _IONBF, 0)
        let a = CommandLine.arguments
        Vault.shared = Vault(root: URL(fileURLWithPath: a[1]))
        Files.folder = URL(fileURLWithPath: a[2])
        Files.home = URL(string: "fishing://app/index.html#test")!
        Shell.makeLocator = { FakeGPS() }
        Task { @MainActor in await Harness(root: URL(fileURLWithPath: a[1])).go() }
    }
    var body: some Scene { WindowGroup { RootView() } }
}
@MainActor struct Harness {
    let root: URL
    var web: WKWebView { Shell.latest!.web }
    func js(_ s: String) async -> String {
        do { return "\(try await web.callAsyncJavaScript(s, contentWorld: .page) ?? "nil")" } catch { return "FAILED \((error as NSError).userInfo["WKJavaScriptExceptionMessage"] ?? error)" }
    }
    func nap(_ s: Double) async { try? await Task.sleep(nanoseconds: UInt64(s * 1e9)) }
    func ready() async { await nap(1); for _ in 0..<16 { if await js("return !!window.T&&T.ready!==false&&document.querySelector('#load').hidden") == "1" { return }; await nap(0.5) }; print("NOT READY", await js("return [typeof T,typeof NATIVE,document.querySelector('#load')?.innerText,document.hidden,location.href].join()")) }
    func spot(_ la: Double, _ lo: Double, _ t: Double) -> CLLocation { CLLocation(coordinate: .init(latitude: la, longitude: lo), altitude: 0, horizontalAccuracy: 5, verticalAccuracy: 5, course: 90, speed: 1, timestamp: Date(timeIntervalSince1970: t)) }
    func picture(_ n: String) async { if let i = try? await web.takeSnapshot(configuration: nil), let d = i.pngData() { try? d.write(to: root.appendingPathComponent(n)) } }
    func go() async {
        while Shell.latest?.web == nil { await nap(0.1) }
        let block = #"[{"trigger":{"url-filter":"^https?://"},"action":{"type":"block"}}]"#
        if let l = try? await WKContentRuleListStore.default().compileContentRuleList(forIdentifier: "off", encodedContentRuleList: block) { web.configuration.userContentController.add(l); print("internet blocked") }
        web.reload(); await ready()
        print("internet reachable:", await js("try{await fetch('https://api.weather.gov/');return true}catch{return false}"))
        print("start:", await js("return JSON.stringify({gl:T.err(),secure:isSecureContext,gps:!document.querySelector('#gps').hidden,lakes:T.lakes.length,forecast:!!T.S.skyAt,alertAt:T.S.alertAt||0,links:document.querySelectorAll('link').length,trips:T.S.trips.length})"))
        await picture("1-home.png")
        print("go fishing:", await js("T.go(T.lakes.find(l=>l.id==='80003000'));await new Promise(r=>setTimeout(r,2500));T.A.start();document.querySelector('#sheet .grid button').click();await new Promise(r=>setTimeout(r,300));if(!T.S.trip)T.A.start();await new Promise(r=>setTimeout(r,500));return JSON.stringify({trip:!!T.S.trip})"), "gps on:", FakeGPS.on)
        let s = Shell.latest!, now = Date().timeIntervalSince1970.rounded()
        s.got([spot(46.8045, -95.0480, now)]); await nap(1)
        s.leave(); s.got([spot(46.8050, -95.0470, now + 60)]); s.got([spot(46.8055, -95.0460, now + 120)]); await nap(1)
        print("while off:", await js("return T.S.trip?.track.length"))
        s.back(); await nap(1)
        print("after:", await js("return JSON.stringify(T.S.trip?.track)"))
        await picture("2-fishing.png")
        print("catch and photo:", await js("const c=document.createElement('canvas');c.width=c.height=50;const b=await new Promise(r=>c.toBlob(r,'image/jpeg'));await NATIVE.photos.put('p12.5',b);const g=await NATIVE.photos.get('p12.5');let bad='kept';try{await NATIVE.photos.put('../x',b)}catch{bad='refused'}T.S.trip.fishes.push({id:12.5,at:Date.now(),who:'Sam',k:'walleye',len:17,pic:'p12.5'});T.A.from('dock');await new Promise(r=>setTimeout(r,500));return [b.size===g.size,(await NATIVE.photos.get('p99'))===undefined,bad].join()"))
        web.reload(); await ready()
        print("restart:", await js("return JSON.stringify([T.S.trip?.track.length,T.S.trip?.fishes.length,T.S.from])"))
        s.webViewWebContentProcessDidTerminate(web); await ready()
        print("crash restart:", await js("return T.S.trip?.fishes.length"))
        let log = root.appendingPathComponent("log.json"), text = try! String(contentsOf: log, encoding: .utf8)
        try! Vault.shared.save(text, now: Date().addingTimeInterval(86400))
        try! Data("{\"trips\":[{".utf8).write(to: log)
        web.reload(); await ready()
        print("damaged file:", await js("return T.S.trip?.fishes.length"))
        do { try Vault.shared.save("{}"); print("empty save: KEPT, wrong") } catch { print("empty save: refused") }
        for i in 2..<22 { try! Vault.shared.save(text, now: Date().addingTimeInterval(86400 * Double(i))) }
        print("backups kept:", Vault.shared.backupFiles().count)
        exit(0)
    }
}
