import CoreLocation

/// The phone's GPS. Runs with the screen off only while a fishing day is going.
class Locator: NSObject, CLLocationManagerDelegate {
    var onFix: ([CLLocation]) -> Void = { _ in }
    var onError: (Int) -> Void = { _ in }
    private var manager: CLLocationManager?
    private var wanted = false
    /// True while a fishing day is going. iOS only honors this if it is set before the app leaves the screen.
    var keepGoing = false { didSet { if keepGoing != oldValue { allow() } } }
    private func allow() {
        manager?.allowsBackgroundLocationUpdates = keepGoing
        manager?.showsBackgroundLocationIndicator = keepGoing
    }

    func start() {
        wanted = true
        if manager == nil {
            let m = CLLocationManager()
            m.desiredAccuracy = kCLLocationAccuracyBest
            m.distanceFilter = 3
            m.activityType = .otherNavigation
            m.pausesLocationUpdatesAutomatically = false
            manager = m
            allow()
            m.delegate = self // also reports the current permission, which begins the updates
        } else { begin() }
    }
    func stop() { wanted = false; manager?.stopUpdatingLocation() }
    func screenOff() { if !keepGoing { manager?.stopUpdatingLocation() } }
    func screenOn() { if wanted { begin() } }
    private func begin() {
        guard wanted, let m = manager else { return }
        switch m.authorizationStatus {
        case .notDetermined: m.requestWhenInUseAuthorization()
        case .denied, .restricted: onError(1)
        default: m.startUpdatingLocation()
        }
    }
    func locationManagerDidChangeAuthorization(_ m: CLLocationManager) { begin() }
    func locationManager(_ m: CLLocationManager, didUpdateLocations l: [CLLocation]) { onFix(l.filter { $0.horizontalAccuracy >= 0 }) }
    func locationManager(_ m: CLLocationManager, didFailWithError e: Error) {
        // iOS can say "denied" for a moment while the app is away, so ask what the setting really is.
        let off = m.authorizationStatus == .denied || m.authorizationStatus == .restricted
        onError(off ? 1 : 2)
    }
}
