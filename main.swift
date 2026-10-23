import Foundation
import EventKit
import AppKit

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
func calendarData(_ c: EKCalendar) -> [String: Any] {
    var result: [String: Any] = ["id": c.calendarIdentifier, "title": c.title, "source": c.source.title, "writable": c.allowsContentModifications, "colorEditable": !c.isImmutable]
    if let rgb = c.color?.usingColorSpace(.sRGB) {
        let channels = [rgb.redComponent, rgb.greenComponent, rgb.blueComponent].map { Int((min(1, max(0, $0)) * 255).rounded()) }
        result["color"] = String(format: "#%02X%02X%02X", channels[0], channels[1], channels[2])
    } else { result["color"] = NSNull() }
    return result
}
func eventData(_ e: EKEvent) -> [String: Any] {
    return ["id": e.eventIdentifier ?? "", "title": e.title ?? "", "start": iso.string(from: e.startDate), "end": iso.string(from: e.endDate), "allDay": e.isAllDay, "calendar": e.calendar.title, "calendarId": e.calendar.calendarIdentifier, "recurring": e.hasRecurrenceRules, "location": e.location ?? "", "notes": e.notes ?? "", "url": e.url?.absoluteString ?? "", "alertsMinutesBefore": (e.alarms ?? []).filter { $0.absoluteDate == nil }.map { -$0.relativeOffset / 60 }]
}
func reminderData(_ reminder: EKReminder) -> [String: Any] {
    var result: [String: Any] = ["id": reminder.calendarItemIdentifier, "title": reminder.title ?? "", "list": reminder.calendar.title, "listId": reminder.calendar.calendarIdentifier, "completed": reminder.isCompleted, "notes": reminder.notes ?? "", "url": reminder.url?.absoluteString ?? ""]
    if let components = reminder.dueDateComponents, let due = Calendar(identifier: .gregorian).date(from: components) {
        result["allDay"] = components.hour == nil && components.minute == nil && components.second == nil
        result["due"] = iso.string(from: due)
        result["timeZone"] = components.timeZone?.identifier ?? "floating"
    }
    result["alarms"] = (reminder.alarms ?? []).compactMap { $0.absoluteDate.map { iso.string(from: $0) } }
    return result
}
func fetchReminders(_ calendars: [EKCalendar]) -> [EKReminder] {
    var fetched: [EKReminder]? = nil
    var finished = false
    store.fetchReminders(matching: store.predicateForReminders(in: calendars)) { result in
        DispatchQueue.main.async { fetched = result; finished = true }
    }
    let deadline = Date().addingTimeInterval(30)
    while !finished && Date() < deadline { _ = RunLoop.current.run(mode: .default, before: Date().addingTimeInterval(0.1)) }
    guard finished, let fetched else { fail("Reminders could not be fetched. No change was made.") }
    return fetched
}
let command = args.first ?? "help"
if command == "help" {
    print("""
    Sirish status
    Sirish calendars
    Sirish set-calendar-color CALENDAR_ID '#RRGGBB'
    Sirish events [START END] [CALENDAR_ID]
    Sirish create CALENDAR_ID TITLE START END [LOCATION] [NOTES] [ALERT_MINUTES_BEFORE_CSV] [URL]
    Sirish update EVENT_ID ORIGINAL_START START END [TITLE]
    Sirish reminders-status
    Sirish reminder-lists
    Sirish reminders LIST_ID
    Sirish create-reminder LIST_ID TITLE DUE [NOTES] [TIME_ZONE] [URL]
    Sirish rename-reminder LIST_ID REMINDER_ID TITLE [NOTES]
    Sirish date-only-reminder LIST_ID REMINDER_ID YYYY-MM-DD CLEAR_NOTES CLEAR_URL
    Dates: YYYY-MM-DD or ISO 8601 with timezone. Updates affect this occurrence only.
    """); exit(0)
}
let reminderCommands = ["reminders-status", "reminder-lists", "reminders", "create-reminder", "rename-reminder", "date-only-reminder"]
let entity: EKEntityType = reminderCommands.contains(command) ? .reminder : .event
if command == "status" || command == "reminders-status" {
    emit(["authorizationStatus": EKEventStore.authorizationStatus(for: entity).rawValue, "fullAccess": EKEventStore.authorizationStatus(for: entity) == .fullAccess]); exit(0)
}
guard (["calendars", "events", "create", "update", "set-calendar-color"] + reminderCommands).contains(command) else { fail("Unknown command. Run help.") }
if command == "set-calendar-color" {
    guard args.count == 3, !args[1].trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
          args[2].range(of: "^#[0-9A-Fa-f]{6}$", options: .regularExpression) != nil, args[2].count == 7 else {
        fail("Usage: set-calendar-color CALENDAR_ID '#RRGGBB'")
    }
}
if command == "create" && !(5...9).contains(args.count) { fail("Usage: create CALENDAR_ID TITLE START END [LOCATION] [NOTES] [ALERT_MINUTES_BEFORE_CSV] [URL]") }
if command == "update" && !(args.count == 5 || args.count == 6) { fail("Usage: update EVENT_ID ORIGINAL_START START END [TITLE]") }
if command == "events" && !(args.count == 1 || args.count == 3 || args.count == 4) { fail("Usage: events [START END] [CALENDAR_ID]") }
if command == "reminders" && args.count != 2 { fail("Usage: reminders LIST_ID") }
if command == "create-reminder" && !(4...7).contains(args.count) { fail("Usage: create-reminder LIST_ID TITLE DUE [NOTES] [TIME_ZONE] [URL]") }
if command == "date-only-reminder" && args.count != 6 { fail("Usage: date-only-reminder LIST_ID REMINDER_ID YYYY-MM-DD CLEAR_NOTES CLEAR_URL") }
if command == "rename-reminder" {
    guard args.count == 4 || args.count == 5 else { fail("Usage: rename-reminder LIST_ID REMINDER_ID TITLE [NOTES]") }
    guard !args[3].trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { fail("A nonblank reminder title is required.") }
}
if command == "create-reminder" {
    guard !args[2].trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { fail("A nonblank reminder title is required.") }
    guard iso.date(from: args[3]) != nil || args[3].count == 10 else { fail("Reminder due time requires an ISO 8601 timestamp with timezone.") }
    if args.count >= 6 && !args[5].isEmpty && TimeZone(identifier: args[5]) == nil { fail("Unknown reminder time zone.") }
}
if EKEventStore.authorizationStatus(for: entity) != .fullAccess {
    var finished = false; var granted = false; var problem: String?
    let completion: EKEventStoreRequestAccessCompletionHandler = { allowed, error in
        DispatchQueue.main.async { granted = allowed; problem = error?.localizedDescription; finished = true }
    }
    if entity == .reminder { store.requestFullAccessToReminders(completion: completion) }
    else { store.requestFullAccessToEvents(completion: completion) }
    let deadline = Date().addingTimeInterval(180)
    while !finished && Date() < deadline { _ = RunLoop.current.run(mode: .default, before: Date().addingTimeInterval(0.1)) }
    let kind = entity == .reminder ? "Reminders" : "Calendars"
    guard finished && granted else { fail(problem ?? "\(kind) access was not granted. Allow access for this helper or its host in System Settings > Privacy & Security > \(kind), then retry.") }
}
switch command {
case "date-only-reminder":
    guard args[3].count == 10, ["true", "false"].contains(args[4]), ["true", "false"].contains(args[5]) else { fail("Use a date and explicit boolean cleanup flags.") }
    let day = date(args[3])
    guard let reminder = store.calendarItem(withIdentifier: args[2]) as? EKReminder, reminder.calendar.calendarIdentifier == args[1], reminder.calendar.allowsContentModifications else { fail("Reminder not found in writable list.") }
    var gregorian = Calendar(identifier: .gregorian); gregorian.timeZone = .current
    var components = gregorian.dateComponents([.year, .month, .day], from: day)
    components.calendar = gregorian
    reminder.dueDateComponents = components
    reminder.startDateComponents = nil
    reminder.alarms = []
    if args[4] == "true" { reminder.notes = nil }
    if args[5] == "true" { reminder.url = nil }
    do { try store.save(reminder, commit: true); emit(reminderData(reminder)) } catch { fail(error.localizedDescription) }

case "rename-reminder":
    guard let list = store.calendar(withIdentifier: args[1]), list.allowedEntityTypes.contains(.reminder), list.allowsContentModifications else { fail("Reminder list not found or not writable.") }
    guard let reminder = store.calendarItem(withIdentifier: args[2]) as? EKReminder, reminder.calendar.calendarIdentifier == list.calendarIdentifier else { fail("Reminder not found in the selected list. Query reminders again for its current ID.") }
    reminder.title = args[3]
    if args.count == 5 { reminder.notes = args[4] }
    do { try store.save(reminder, commit: true); emit(reminderData(reminder)) } catch { fail(error.localizedDescription) }
case "reminder-lists":
    emit(store.calendars(for: .reminder).map { ["id": $0.calendarIdentifier, "title": $0.title, "source": $0.source.title, "writable": $0.allowsContentModifications] as [String: Any] })
case "reminders":
    guard let list = store.calendar(withIdentifier: args[1]), list.allowedEntityTypes.contains(.reminder) else { fail("Reminder list not found.") }
    let reminders = fetchReminders([list])
    emit(["count": reminders.count, "reminders": reminders.map(reminderData)])
case "create-reminder":
    let due = date(args[3])
    let dateOnly = args[3].count == 10
    guard let list = store.calendar(withIdentifier: args[1]), list.allowedEntityTypes.contains(.reminder), list.allowsContentModifications else { fail("Reminder list not found or not writable.") }
    var link: URL? = nil
    if args.count == 7 {
        guard let value = URL(string: args[6]), let scheme = value.scheme, ["https", "http", "message"].contains(scheme.lowercased()) else { fail("URL must use https, http, or message.") }
        link = value
    }
    // Suppress an exact repeat after an uncertain save; notes distinguish same-named homework for different courses.
    let notes = args.count >= 5 ? args[4] : ""
    if let existing = fetchReminders([list]).first(where: { reminder in
        guard reminder.title == args[2], reminder.url == link, (reminder.notes ?? "") == notes, let components = reminder.dueDateComponents, let existingDue = Calendar(identifier: .gregorian).date(from: components) else { return false }
        return (components.hour == nil) == dateOnly && abs(existingDue.timeIntervalSince(due)) < 1
    }) {
        var result = reminderData(existing); result["alreadyExists"] = true; emit(result); break
    }
    var gregorian = Calendar(identifier: .gregorian)
    gregorian.timeZone = args.count >= 6 && !args[5].isEmpty ? TimeZone(identifier: args[5])! : .current
    var components = gregorian.dateComponents(dateOnly ? [.year, .month, .day] : [.year, .month, .day, .hour, .minute, .second], from: due)
    components.calendar = gregorian; components.timeZone = dateOnly ? nil : gregorian.timeZone
    let reminder = EKReminder(eventStore: store)
    reminder.calendar = list; reminder.title = args[2]; reminder.notes = notes; reminder.url = link
    reminder.dueDateComponents = components
    if !dateOnly { reminder.addAlarm(EKAlarm(absoluteDate: due)) }
    do { try store.save(reminder, commit: true); emit(reminderData(reminder)) } catch { fail(error.localizedDescription) }
case "calendars":
    emit(store.calendars(for: .event).map(calendarData))
case "set-calendar-color":
    guard let c = store.calendars(for: .event).first(where: { $0.calendarIdentifier == args[1] }), !c.isImmutable else {
        fail("Event calendar not found or its properties cannot be edited.")
    }
    let hex = UInt32(args[2].dropFirst(), radix: 16)!
    c.color = NSColor(srgbRed: CGFloat((hex >> 16) & 255) / 255, green: CGFloat((hex >> 8) & 255) / 255, blue: CGFloat(hex & 255) / 255, alpha: 1)
    do {
        try store.saveCalendar(c, commit: true)
        store.reset()
        guard let saved = store.calendar(withIdentifier: args[1]) else { fail("Saved calendar could not be read back. Query calendars before retrying.") }
        emit(calendarData(saved))
    } catch { fail(error.localizedDescription) }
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
    if args.count >= 6 { e.location = args[5] }
    if args.count >= 7 { e.notes = args[6] }
    if args.count >= 8 && !args[7].isEmpty {
        let parts = args[7].split(separator: ",", omittingEmptySubsequences: false)
        let minutes = parts.compactMap { Int($0) }
        guard minutes.count == parts.count, minutes.allSatisfy({ $0 >= 0 && $0 <= 525600 }) else { fail("Alerts must be comma-separated minutes before start, between 0 and 525600.") }
        e.alarms = Array(Set(minutes)).sorted(by: >).map { EKAlarm(relativeOffset: -Double($0) * 60) }
    }
    if args.count == 9 {
        guard let link = URL(string: args[8]), let scheme = link.scheme, ["https", "http", "message"].contains(scheme.lowercased()) else { fail("URL must use https, http, or message.") }
        e.url = link
    }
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
