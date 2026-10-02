import Foundation
import EventKit

let store = EKEventStore()
let args = Array(CommandLine.arguments.dropFirst())
let iso = ISO8601DateFormatter()
func emit(_ value: Any) {
    if let data = try? JSONSerialization.data(withJSONObject: value, options: [.prettyPrinted, .sortedKeys]), let str = String(data: data, encoding: .utf8) { print(str) }
}
func fail(_ message: String) -> Never { emit(["error": message]); exit(1) }
func date(_ value: String) -> Date {
    if let d = iso.date(from: value) { return d }
    let f = DateFormatter(); f.locale = Locale(identifier: "en_US_POSIX"); f.timeZone = .current; f.dateFormat = "yyyy-MM-dd"; f.isLenient = false
    if value.count == 10, let d = f.date(from: value) { return d }
    fail("Invalid date. Use YYYY-MM-DD (local midnight) or ISO 8601 with timezone.")
}
func calendar(_ id: String) -> EKCalendar {
    guard let c = store.calendar(withIdentifier: id), c.allowsContentModifications else { fail("Calendar not found or not writable.") }; return c
}
func eventData(_ e: EKEvent) -> [String: Any] {
    return ["id": e.eventIdentifier ?? "", "title": e.title ?? "", "start": iso.string(from: e.startDate), "end": iso.string(from: e.endDate), "allDay": e.isAllDay, "calendar": e.calendar.title, "calendarId": e.calendar.calendarIdentifier, "recurring": e.hasRecurrenceRules]
}
let command = args.first ?? "help"
if command == "help" {
    print("""
    CalendarHelper status
    CalendarHelper calendars
    CalendarHelper events [START END] [CALENDAR_ID]
    CalendarHelper create CALENDAR_ID TITLE START END
    CalendarHelper update EVENT_ID ORIGINAL_START START END [TITLE]
    Dates: YYYY-MM-DD or ISO 8601 with timezone. Updates affect this occurrence only.
    """); exit(0)
}
if command == "status" {
    emit(["authorizationStatus": EKEventStore.authorizationStatus(for: .event).rawValue, "fullAccess": EKEventStore.authorizationStatus(for: .event) == .fullAccess]); exit(0)
}
guard ["calendars", "events", "create", "update"].contains(command) else { fail("Unknown command. Run help.") }
if command == "create" && args.count != 5 { fail("Usage: create CALENDAR_ID TITLE START END") }
if command == "update" && !(args.count == 5 || args.count == 6) { fail("Usage: update EVENT_ID ORIGINAL_START START END [TITLE]") }
if command == "events" && !(args.count == 1 || args.count == 3 || args.count == 4) { fail("Usage: events [START END] [CALENDAR_ID]") }
if EKEventStore.authorizationStatus(for: .event) != .fullAccess {
    var finished = false; var granted = false; var problem: String?
    store.requestFullAccessToEvents { allowed, error in
        DispatchQueue.main.async { granted = allowed; problem = error?.localizedDescription; finished = true }
    }
    let deadline = Date().addingTimeInterval(180)
    while !finished && Date() < deadline { _ = RunLoop.current.run(mode: .default, before: Date().addingTimeInterval(0.1)) }
    guard finished && granted else { fail(problem ?? "Calendar access was not granted. Allow Calendar access for this helper or its host in System Settings > Privacy & Security > Calendars, then retry.") }
}
switch command {
case "calendars":
    emit(store.calendars(for: .event).map { ["id": $0.calendarIdentifier, "title": $0.title, "source": $0.source.title, "writable": $0.allowsContentModifications] as [String: Any] })
case "events":
    let start = args.count >= 3 ? date(args[1]) : Date()
    let end = args.count >= 3 ? date(args[2]) : Calendar.current.date(byAdding: .day, value: 7, to: start)!
    guard end > start, end.timeIntervalSince(start) <= 366 * 86400 else { fail("Choose an increasing date range of at most 366 days.") }
    var selected: [EKCalendar]? = nil
    if args.count == 4 { guard let c = store.calendar(withIdentifier: args[3]) else { fail("Calendar not found.") }; selected = [c] }
    let events = store.events(matching: store.predicateForEvents(withStart: start, end: end, calendars: selected)).sorted { $0.startDate < $1.startDate }
    emit(["start": iso.string(from: start), "end": iso.string(from: end), "count": events.count, "events": events.map(eventData)])
case "create":
    let start = date(args[3]); let end = date(args[4]); guard end > start else { fail("End must be after start.") }
    let e = EKEvent(eventStore: store); e.calendar = calendar(args[1]); e.title = args[2]; e.startDate = start; e.endDate = end
    do { try store.save(e, span: .thisEvent, commit: true); emit(eventData(e)) } catch { fail(error.localizedDescription) }
case "update":
    let original = date(args[2]); let start = date(args[3]); let end = date(args[4]); guard end > start else { fail("End must be after start.") }
    let matches = store.events(matching: store.predicateForEvents(withStart: original.addingTimeInterval(-1), end: original.addingTimeInterval(1), calendars: nil)).filter { $0.eventIdentifier == args[1] && abs($0.startDate.timeIntervalSince(original)) < 1 }
    guard matches.count == 1, let e = matches.first, e.calendar.allowsContentModifications else { fail("Event not found or not writable. Query events again to get a current identifier.") }
    guard !e.isAllDay else { fail("This helper currently updates timed events only.") }
    guard !e.hasAttendees else { fail("This helper currently updates events without attendees only.") }
    e.startDate = start; e.endDate = end; if args.count == 6 { e.title = args[5] }
    do { try store.save(e, span: .thisEvent, commit: true); emit(eventData(e)) } catch { fail(error.localizedDescription) }
default: break
}
