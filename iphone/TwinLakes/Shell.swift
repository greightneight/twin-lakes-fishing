import CoreLocation
import SwiftUI
import UIKit
import WebKit

struct RootView: View {
    var body: some View { Holder().ignoresSafeArea().background(Color(red: 0.04, green: 0.07, blue: 0.086)).preferredColorScheme(.dark) }
}
private struct Holder: UIViewControllerRepresentable {
    func makeUIViewController(context: Context) -> Shell { Shell() }
    func updateUIViewController(_ c: Shell, context: Context) {}
}

/// Hands the page its files from inside the app, so nothing needs a signal.
final class Files: NSObject, WKURLSchemeHandler {
    static let scheme = "fishing"
    static var home = URL(string: "fishing://app/index.html")!
    static var folder = Bundle.main.resourceURL!.appendingPathComponent("look")
    private static let types = ["html": "text/html; charset=utf-8", "json": "application/json", "png": "image/png", "webp": "image/webp"]

    func webView(_ w: WKWebView, start t: WKURLSchemeTask) {
        guard let u = t.request.url else { return t.didFailWithError(URLError(.badURL)) }
        let path = String(u.path.dropFirst()), type: String, data: Data?
        if path.hasPrefix("_photo/") {
            type = "image/jpeg"; data = Vault.shared.getPhoto(String(path.dropFirst(7)))
        } else {
            type = Files.types[(path as NSString).pathExtension] ?? "application/octet-stream"
            data = path.contains("..") ? nil : try? Data(contentsOf: Files.folder.appendingPathComponent(path))
        }
        let r = HTTPURLResponse(url: u, statusCode: data == nil ? 404 : 200, httpVersion: "HTTP/1.1",
                                headerFields: ["Content-Type": type, "Content-Length": String(data?.count ?? 0), "Cache-Control": "no-store"])!
        t.didReceive(r); t.didReceive(data ?? Data()); t.didFinish()
    }
    func webView(_ w: WKWebView, stop t: WKURLSchemeTask) {}
}

final class Shell: UIViewController, WKNavigationDelegate, WKUIDelegate, WKScriptMessageHandlerWithReply {
    static var makeLocator: () -> Locator = { Locator() }
    static var latest: Shell?
    private(set) var web: WKWebView!
    private lazy var gps = Shell.makeLocator()
    private var fishing = false { didSet { gps.keepGoing = fishing } }
    private var away = false, held: [CLLocation] = []

    override func viewDidLoad() {
        super.viewDidLoad()
        Shell.latest = self
        let c = WKWebViewConfiguration()
        c.setURLSchemeHandler(Files(), forURLScheme: Files.scheme)
        c.userContentController.addScriptMessageHandler(self, contentWorld: .page, name: "native")
        web = WKWebView(frame: view.bounds, configuration: c)
        web.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        web.navigationDelegate = self
        web.uiDelegate = self
        web.isOpaque = false
        web.backgroundColor = .clear
        web.scrollView.contentInsetAdjustmentBehavior = .never
        web.scrollView.bounces = false
        web.allowsLinkPreview = false
        #if DEBUG
        web.isInspectable = true
        #endif
        view.addSubview(web)
        gps.onFix = { [weak self] in self?.got($0) }
        gps.onError = { [weak self] in if self?.away == false { self?.run("NATIVE.noFix(\($0))") } }
        let n = NotificationCenter.default
        n.addObserver(self, selector: #selector(leave), name: UIApplication.didEnterBackgroundNotification, object: nil)
        n.addObserver(self, selector: #selector(back), name: UIApplication.willEnterForegroundNotification, object: nil)
        web.load(URLRequest(url: Files.home))
    }

    private func run(_ js: String) { web.evaluateJavaScript(js) { _, e in if let e { print("page:", e) } } }

    // MARK: GPS. Points that arrive while the screen is off wait here, then go to the page with their real times.
    func got(_ l: [CLLocation]) {
        held += l
        if !away { flush() }
    }
    private func flush() {
        guard !held.isEmpty else { return }
        let rows = held.map { [$0.coordinate.latitude, $0.coordinate.longitude, $0.horizontalAccuracy, $0.course, $0.speed, ($0.timestamp.timeIntervalSince1970 * 1000).rounded()] }
        held = []
        if let d = try? JSONSerialization.data(withJSONObject: rows) { run("NATIVE.fixes(\(String(decoding: d, as: UTF8.self)))") }
    }
    @objc func leave() { away = true; gps.screenOff() }
    @objc func back() { away = false; flush(); gps.screenOn() }

    // MARK: what the page can ask the phone to do
    func userContentController(_ c: WKUserContentController, didReceive m: WKScriptMessage, replyHandler reply: @escaping (Any?, String?) -> Void) {
        guard m.frameInfo.isMainFrame, m.frameInfo.securityOrigin.`protocol` == Files.scheme, let b = m.body as? [String: Any], let what = b["do"] as? String else { return reply(nil, "no") }
        do {
            switch what {
            case "save":
                let t = b["text"] as? String ?? ""
                try Vault.shared.save(t)
                noteTrip(t)
            case "photo":
                guard let k = b["key"] as? String, let s = b["data"] as? String, let d = Data(base64Encoded: s), !d.isEmpty else { return reply(nil, "photo") }
                try Vault.shared.putPhoto(k, d)
            case "dropPhoto": Vault.shared.dropPhoto(b["key"] as? String ?? "")
            case "gps": b["on"] as? Bool == true ? gps.start() : gps.stop()
            case "awake": UIApplication.shared.isIdleTimerDisabled = b["on"] as? Bool == true
            case "buzz": UINotificationFeedbackGenerator().notificationOccurred(.success)
            case "share": try share(b["name"] as? String ?? "fishing.json", b["text"] as? String ?? "")
            default: return reply(nil, "unknown")
            }
            reply(true, nil)
        } catch { reply(nil, error.localizedDescription) }
    }
    private func noteTrip(_ text: String) {
        let o = (try? JSONSerialization.jsonObject(with: Data(text.utf8))) as? [String: Any], t = o?["trip"] as? [String: Any]
        fishing = t != nil && t?["sample"] as? Bool != true
    }
    private func share(_ name: String, _ text: String) throws {
        let u = FileManager.default.temporaryDirectory.appendingPathComponent((name as NSString).lastPathComponent)
        try Data(text.utf8).write(to: u, options: .atomic)
        let v = UIActivityViewController(activityItems: [u], applicationActivities: nil)
        v.popoverPresentationController?.sourceView = view
        v.popoverPresentationController?.sourceRect = CGRect(x: view.bounds.midX, y: view.bounds.midY, width: 1, height: 1)
        present(v, animated: true)
    }

    // MARK: pages
    /// Every load starts from what is on disk right now, so a restart can never bring back an old log.
    private func freshScript() {
        let saved = Vault.shared.load()
        if let saved { noteTrip(saved) }
        let quoted = saved.flatMap { try? JSONEncoder().encode($0) }.map { String(decoding: $0, as: UTF8.self) } ?? "null"
        let u = web.configuration.userContentController
        u.removeAllUserScripts()
        u.addUserScript(WKUserScript(source: Shell.bridge.replacingOccurrences(of: "SAVED", with: quoted), injectionTime: .atDocumentStart, forMainFrameOnly: true))
    }
    func webView(_ w: WKWebView, decidePolicyFor a: WKNavigationAction, decisionHandler done: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let u = a.request.url else { return done(.cancel) }
        if u.scheme == Files.scheme, a.targetFrame?.isMainFrame == true { freshScript(); return done(.allow) }
        if u.scheme == "https", a.navigationType == .linkActivated { UIApplication.shared.open(u) }
        done(.cancel)
    }
    func webViewWebContentProcessDidTerminate(_ w: WKWebView) { gps.stop(); w.load(URLRequest(url: Files.home)) }
    func webView(_ w: WKWebView, requestDeviceOrientationAndMotionPermissionFor o: WKSecurityOrigin, initiatedByFrame f: WKFrameInfo, decisionHandler done: @escaping (WKPermissionDecision) -> Void) { done(.grant) }

    static let bridge = #"""
    (()=>{const ask=(what,x)=>webkit.messageHandlers.native.postMessage({do:what,...x}),W=new Map();let n=0;
    const geo={watchPosition(ok,no){const i=++n;W.set(i,[ok,no]);if(W.size===1)ask('gps',{on:true});return i},clearWatch(i){if(W.delete(i)&&!W.size)ask('gps',{on:false})}};
    const put=(k,v)=>Object.defineProperty(navigator,k,{value:v,configurable:true});
    put('geolocation',geo);put('vibrate',()=>{ask('buzz');return true});
    put('wakeLock',{request:async()=>{await ask('awake',{on:true});return{release:()=>ask('awake',{on:false})}}});
    window.NATIVE={saved:SAVED,save:text=>ask('save',{text}),share:(name,text)=>ask('share',{name,text}),
     photos:{put:async(key,b)=>ask('photo',{key,data:await new Promise((ok,no)=>{const r=new FileReader;r.onload=()=>ok(r.result.split(',')[1]);r.onerror=no;r.readAsDataURL(b)})}),
      get:async k=>{const r=await fetch('/_photo/'+k);return r.ok?r.blob():undefined},del:key=>ask('dropPhoto',{key})},
     fixes(l){for(const[latitude,longitude,accuracy,c,s,timestamp]of l)for(const[ok]of[...W.values()])ok({coords:{latitude,longitude,accuracy,heading:c<0?null:c,speed:s<0?null:s},timestamp})},
     noFix(code){for(const[,no]of[...W.values()])no?.({code})}}})();
    """#
}
