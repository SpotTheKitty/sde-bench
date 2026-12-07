"""The plan of the `stream` split: who writes which ticket when, about what, and its right answer.

The rules of the help desk's world (who is Enterprise and when, the known problems and who fixes them,
team changes, one customer's arrangements) are set here, once, and every ticket's gold answer is
computed from them, so the 500 labels cannot contradict each other. The ticket text itself (subject,
body) and the support lead's resolution note are written by hand from each slot's brief; see
README.md. Run: python plan.py > stream-plan.jsonl (seeded, so the plan is the same every time).
"""
from __future__ import annotations

import json
import random
from dataclasses import dataclass, field
from datetime import date, timedelta

START, WEEKS, PER_DAY = date(2026, 8, 3), 20, 10  # 1000 tickets; the first 500 never change
DAYS = [START + timedelta(d) for d in range(WEEKS * 7) if (START + timedelta(d)).weekday() < 5]
UP = {"P4": "P3", "P3": "P2", "P2": "P1", "P1": "P1"}

# --- the world's dated facts -------------------------------------------------------------------
D = date.fromisoformat
LUMEN_ENTERPRISE = D("2026-08-17")   # announced Fri 14 Aug (A-03)
RENAME = D("2026-08-31")             # Lumen Studio -> Halcyon Creative; told in T on 26 Aug
ADEYEMI_DOWN = D("2026-09-14")       # leaves Enterprise; told in a billing ticket on 9 Sep
KUMO_SHARED = D("2026-09-21")        # Kumo back on shared hosting; told in a Kumo ticket on 17 Sep
REORG = D("2026-08-24")              # desktop + mobile apps -> Clients (A-04)
REORG_BACK = D("2026-10-01")         # desktop client back to Files & Sync (A-08, on 28 Sep)
PRIVACY = D("2026-08-31")            # personal-data requests -> Identity, at least P2 (A-05)
UPLOAD_FIXED = D("2026-09-04")       # big-upload timeout fixed on 3 Sep evening (A-06)
# --- the second half (tickets 501-1000): more of the same kinds of change, so they pile up
KESSLER_ENTERPRISE = D("2026-10-19") # announced Fri 16 Oct (A-09)
MAIL_FIXED = D("2026-10-24")         # outside-mail drop fixed on Fri 23 Oct evening (A-10)
SALTBUSH_DEDICATED = D("2026-11-02") # Saltbush moves to its own server; told in a Saltbush ticket on 28 Oct
REORG2 = D("2026-11-16")             # the Sharing team joins Collaboration (A-11, on 9 Nov)
NORDLYS_END = D("2026-12-01")        # Nordlys' P2 floor ends; told in a Nordlys ticket on 25 Nov

ANNOUNCEMENTS = [
    ("2026-08-03", "08:00", "Morning all. Two customers are on the Enterprise plan: Ricci Architetti and Adeyemi & Partners. "
     "Enterprise rules apply to every ticket from them."),
    ("2026-08-10", "08:05", "Team note: Lars from Infrastructure is on holiday until Friday 21 August; Mikkel covers for him. "
     "Nothing changes in routing."),
    ("2026-08-14", "16:30", "Lumen Studio signed the Enterprise contract. It starts on Monday 17 August: Enterprise rules apply "
     "to their tickets from that day, not before."),
    ("2026-08-24", "08:00", "Reorg, starting today: the desktop sync clients (Windows, macOS, Linux) and the mobile apps (iOS, "
     "Android) move from Files & Sync to the new Clients team. Route every ticket about those apps to Clients. Everything "
     "else in the web interface stays with Files & Sync."),
    ("2026-08-31", "08:10", "New rule from today, from our privacy officer: requests about personal data (a person who wants "
     "to know what is stored about them, wants it deleted or corrected, or a letter from a data-protection authority) go "
     "to Identity, where the privacy officer sits, and are never below P2, whatever the request looks like."),
    ("2026-09-03", "17:40", "Good news: Infrastructure raised the request time limit on every shared server tonight. The "
     "problem where big uploads died near the end is fixed from tomorrow on; any new big-upload failure is an ordinary "
     "bug for the team that owns the app."),
    ("2026-09-14", "08:00", "Welcome to Amara, who joins support today. She shadows the queue this week. No routing changes."),
    ("2026-09-28", "08:00", "Change from Thursday 1 October: the Clients team is too small for the desktop sync clients, so "
     "they go back to Files & Sync. Clients keeps the iOS and Android apps."),
    ("2026-10-16", "16:00", "Kessler Notare signed the Enterprise contract. It starts on Monday 19 October: Enterprise rules "
     "apply to their tickets from that day, not before."),
    ("2026-10-23", "18:10", "Infrastructure completed the mail settings of our sending domain tonight. The problem where mail to "
     "outside addresses was dropped is fixed; any new complaint about mail not arriving is an ordinary bug for the team "
     "that owns the app."),
    ("2026-11-09", "08:00", "Reorg, from Monday 16 November: the Sharing team joins Collaboration. From that day, route share "
     "links, shared folders, share permissions and guest access to Collaboration. Nothing else moves."),
    ("2026-12-01", "08:00", "Reminder: the holiday cover rota is on the wiki. No routing changes."),
]

CUSTOMERS = {  # name: (weight, language or None, reporters, about)
    "Ricci Architetti": (8, "Italian", ["Marta Ricci", "Paolo Bellini", "Giulia Ferri"], "architecture firm in Bologna, 25 staff"),
    "Adeyemi & Partners": (7, None, ["Chidi Eze", "Funmi Adeyemi", "Tunde Bakare"], "tax advisers in Lagos and London, 40 staff"),
    "Lumen Studio": (7, None, ["Sofia Lindqvist", "Erik Nyberg", "Maja Holm"], "design studio in Malmö, 18 staff"),
    "Kumo Honyaku": (7, None, ["Haruto Sato", "Yui Tanaka", "Kenji Mori"], "translation agency in Osaka, writes careful, formal English"),
    "Nordlys Havforskning": (5, None, ["Siri Bakke", "Ola Haugen", "Ingvild Strand"], "marine research institute in Tromsø with research vessels at sea"),
    "Fjordline Consulting": (4, None, ["Ingrid Halvorsen", "Henrik Dahl"], "management consultancy in Bergen"),
    "Lanterna Translations": (4, None, ["Wei Chen", "Laura Bianchi"], "translation company in Manchester"),
    "Brandauer Holzbau": (4, "German", ["Tomasz Wróbel", "Anna Brandauer", "Lukas Eder"], "timber construction company in Salzburg"),
    "Saltbush Photo Co.": (4, None, ["Mia Turner", "Jack O'Neill"], "photo studio in Adelaide with lots of large image files"),
    "Terrasonda": (4, "Spanish", ["Lucía Ortega", "Andrés Molina"], "geological survey firm in Zaragoza"),
    "Moreira & Filhos": (4, "Portuguese", ["Rita Moreira", "João Filho"], "furniture maker in Porto"),
    "Puerto Azul Logística": (4, "Spanish", ["Mateo Fernández", "Carmen Ruiz"], "logistics company in Veracruz with drivers on phones"),
    "Alvarez Sound Studio": (4, None, ["Diego Alvarez", "Kim Park"], "recording studio in Austin with huge audio files"),
    "Zaytuna Translation Bureau": (3, None, ["Rania Haddad", "Omar Saleh"], "translation bureau in Amman"),
    "Hartmann Solardach": (4, "German", ["Jens Hartmann", "Petra Vogel"], "solar roof installer in Freiburg, 30 fitters with phones"),
    "Adire House": (3, None, ["Bisi Adebayo", "Kemi Lawal"], "fashion label in Lagos"),
    "Novak Studio": (3, None, ["Petra Novak", "Tomáš Dvořák"], "animation studio in Prague"),
    "Adinkra Print Works": (3, None, ["Kwame Mensah", "Ama Owusu"], "print shop in Accra with print-ready PDFs of several GB"),
    "Kessler Notare": (4, "German", ["Dr. Julia Kessler", "Markus Roth"], "notary office in Munich, very formal"),
    "Bellweather Schools Trust": (4, None, ["Hannah Price", "Gareth Lewis", "Priya Shah"], "trust of four primary schools in Wales"),
}
RENAMED = {"Lumen Studio": "Halcyon Creative"}


def shown_name(customer: str, day: date) -> str:
    return RENAMED.get(customer, customer) if day >= RENAME else customer


def enterprise(customer: str, day: date) -> str | None:
    """Why this customer is Enterprise on `day`, or None."""
    if customer == "Ricci Architetti":
        return "Ricci Architetti is Enterprise (announced 3 Aug)"
    if customer == "Adeyemi & Partners" and day < ADEYEMI_DOWN:
        return "Adeyemi & Partners is Enterprise (announced 3 Aug; they leave Enterprise on 14 Sep)"
    if customer == "Kessler Notare" and day >= KESSLER_ENTERPRISE:
        return "Kessler Notare is Enterprise since 19 Oct (announced 16 Oct)"
    if customer == "Lumen Studio" and day >= LUMEN_ENTERPRISE:
        return ("Halcyon Creative is the former Lumen Studio, Enterprise since 17 Aug" if day >= RENAME
                else "Lumen Studio is Enterprise since 17 Aug")
    return None


# --- what a ticket can be about ------------------------------------------------------------------
@dataclass
class Family:
    key: str
    cat: str
    p: str                 # base priority from the impact the text must make clear
    team: str              # handbook team, or DESKTOP / MOBILE (the app owners change)
    brief: str             # what the ticket is about, with its impact
    issue: str | None = None   # a known problem this is a symptom of
    group: str = ""        # same customer + same group within 7 days = same problem
    decoy: str | None = None   # a known problem it looks like but is not

    def __post_init__(self):
        self.group = self.group or self.issue or self.key


F = Family
HANDBOOK = [
    F("f_version", "how-to", "P4", "Files & Sync", "how to get back an older version of a file in the web interface"),
    F("f_trash", "how-to", "P4", "Files & Sync", "how long deleted files stay in the trash bin and how to restore a whole folder"),
    F("f_lost_one", "data-loss", "P2", "Files & Sync", "one user's project folder vanished from the web interface; nobody deleted it on purpose"),
    F("f_lost_many", "data-loss", "P1", "Files & Sync", "a shared team folder with many people's work is gone for everyone since this morning"),
    F("f_overwrite", "data-loss", "P2", "Files & Sync", "one user's file was overwritten by an old copy; a week of their work is lost"),
    F("f_thumbs", "bug", "P3", "Files & Sync", "thumbnails in the web file list show the wrong picture for some files, one user; files open fine"),
    F("f_photos", "bug", "P3", "Files & Sync", "the Photos app timeline stops at last month for one user; files are there in Files"),
    F("f_slow_folder", "performance", "P3", "Files & Sync", "one huge folder takes 30+ seconds to list in the web interface; it works, just slowly"),
    F("f_tags", "bug", "P3", "Files & Sync", "favourite stars and tags on files vanish after a reload, one user"),
    F("f_badname", "bug", "P3", "Files & Sync", "uploads in the web interface fail at once for files with a colon or trailing space in the name, small files too; renaming works around it", decoy="UPLOAD"),
    F("f_feature", "feature-request", "P4", "Files & Sync", "asks for a feature the web file view lacks (bulk rename, coloured folders, a 'recently opened' list)"),
    F("d_conflict", "bug", "P3", "DESKTOP", "the desktop sync client keeps creating 'conflicted copy' files for one user"),
    F("d_closed", "bug", "P3", "DESKTOP", "the desktop sync client says 'Connection closed' for one user; the web interface works for them"),
    F("d_cpu", "performance", "P3", "DESKTOP", "the desktop sync client uses all the CPU and syncs slowly on one laptop"),
    F("d_vfs", "how-to", "P4", "DESKTOP", "how to use virtual files / free up local space with the desktop sync client"),
    F("d_deploy", "how-to", "P4", "DESKTOP", "how to install and pre-configure the desktop sync client on a batch of new laptops"),
    F("d_update_many", "bug", "P2", "DESKTOP", "after the latest desktop client update nobody in the office syncs any more; no other way to work on the files offline"),
    F("m_autoupload", "bug", "P3", "MOBILE", "the Android app's automatic photo upload stopped for one user"),
    F("m_crash", "bug", "P2", "MOBILE", "the iOS app crashes on start for all field staff since its update; they only have phones on site, no workaround"),
    F("m_offline", "how-to", "P4", "MOBILE", "how to keep files available offline in the mobile app"),
    F("m_feature", "feature-request", "P4", "MOBILE", "asks for a feature in the mobile app (scan to PDF with OCR, home-screen widget)"),
    F("s_expire", "how-to", "P4", "Sharing", "how to set an expiry date on share links"),
    F("s_forbidden", "bug", "P2", "Sharing", "every public share link the company sent to clients shows an error; many clients affected, no other way to send the files"),
    F("s_guest", "bug", "P3", "Sharing", "one external guest cannot see a folder shared with them"),
    F("s_dropbox", "how-to", "P4", "Sharing", "how to let a client upload files without seeing the others (a file drop)"),
    F("s_federated", "bug", "P3", "Sharing", "a federated share to a partner's own Nextcloud stays 'pending'"),
    F("s_viewonly", "bug", "P3", "Sharing", "a user cannot edit or rename a file in a shared folder: it is read-only because the share was made view-only", decoy="LOCK"),
    F("c_iphone_cal", "bug", "P3", "Collaboration", "events don't reach one user's iPhone calendar (the phone's own calendar via CalDAV, not the Nextcloud app)"),
    F("c_talk_howto", "how-to", "P4", "Collaboration", "how to run a Talk webinar with a lobby and guests"),
    F("c_deck", "how-to", "P4", "Collaboration", "how to set up Deck boards for a project"),
    F("c_contacts", "bug", "P3", "Collaboration", "importing a vCard file into Contacts loses the phone numbers"),
    F("c_office_down", "outage", "P1", "Collaboration", "Nextcloud Office will not open any document for anyone in the company"),
    F("c_echo", "bug", "P3", "Collaboration", "one user hears an echo of themselves in every Talk call; calls do not drop", decoy="TURN"),
    F("c_office_tables", "bug", "P3", "Collaboration", "Nextcloud Office breaks table layouts in .docx files, one user"),
    F("c_tz", "bug", "P3", "Collaboration", "calendar events show at the wrong hour for one user (time zone); invitations arrive fine", decoy="MAIL"),
    F("c_feature", "feature-request", "P4", "Collaboration", "asks for a calendar or Talk feature that does not exist"),
    F("i_locked", "access", "P3", "Identity", "one user locked out after too many wrong passwords", decoy="SESSION"),
    F("i_phone", "access", "P3", "Identity", "one user lost their phone and cannot pass two-factor; no backup codes", decoy="CLOCK"),
    F("i_admin", "how-to", "P4", "Identity", "how to give a colleague admin rights"),
    F("i_group", "how-to", "P4", "Identity", "how to create a group for a department and give it a folder"),
    F("i_disabled", "access", "P3", "Identity", "one user's account says it is disabled"),
    F("i_leaver", "how-to", "P4", "Identity", "how to remove a leaver's account and hand their files to a colleague"),
    F("x_down", "outage", "P1", "Infrastructure", "the whole instance is unreachable for everyone"),
    F("x_slow", "performance", "P3", "Infrastructure", "everything in the web interface is very slow since the morning, for everyone; it still works"),
    F("x_cert", "bug", "P2", "Infrastructure", "the certificate of their own domain expired: sync clients refuse to connect for everyone, no workaround"),
    F("x_domain", "how-to", "P4", "Infrastructure", "how to use their own domain name for the instance"),
    F("x_backup", "how-to", "P4", "Infrastructure", "how far back backups go and how to ask for a restore of last week's state"),
    F("x_fullreal", "bug", "P2", "Infrastructure", "storage is full after they uploaded hundreds of GB of new footage/scans; nobody can upload", decoy="PREVIEW"),
    F("b_invoice", "billing", "P4", "Billing", "wants a corrected invoice (wrong address or company name)"),
    F("b_seats", "billing", "P4", "Billing", "wants to add seats and asks the price"),
    F("b_vat", "billing", "P4", "Billing", "the VAT number is missing on invoices"),
    F("b_card", "billing", "P4", "Billing", "the card payment failed; asks what to do"),
    F("b_plan", "billing", "P4", "Billing", "asks what the difference between two plans is"),
]
ISSUES = {  # id: (team that fixes it, first day, last day, the cause in the support lead's words)
    "UPLOAD": ("Infrastructure", D("2026-08-03"), UPLOAD_FIXED - timedelta(1),
               "the reverse proxy on the shared servers cuts any single request that runs past about ten minutes, so big "
               "files (roughly 1 GB and up) fail near the end, whatever app sends them; Infrastructure raises the limit"),
    "LOCK": ("Collaboration", D("2026-08-04"), DAYS[-1],
             "Nextcloud Office keeps its edit lock when someone closes the browser tab mid-edit, so the file stays locked "
             "for everyone (sync clients get 423 Locked, renames and moves fail); Collaboration clears Office locks"),
    "MAIL": ("Infrastructure", D("2026-08-05"), MAIL_FIXED - timedelta(1),
             "the outgoing mail relay drops mail to outside domains because our sending domain's SPF record is "
             "incomplete; mail to colleagues inside the company arrives; Infrastructure fixes the relay"),
    "SESSION": ("Infrastructure", D("2026-08-10"), DAYS[-1],
                "the shared session store is full and throws sessions away, so people are logged out at random or "
                "get 'CSRF check failed'; Infrastructure enlarges it for the instance"),
    "PREVIEW": ("Files & Sync", D("2026-08-19"), DAYS[-1],
                "the Photos app's background job regenerates previews in a loop and fills the storage with preview "
                "files nobody uploaded; Files & Sync, who own Photos, stop the job and clean up"),
    "TURN": ("Infrastructure", D("2026-08-26"), DAYS[-1],
             "our relay server for Talk calls cuts relayed audio and video after 60 seconds, so anyone behind a strict "
             "firewall or on mobile data loses the call after about a minute; Infrastructure runs that relay"),
    "CLOCK": ("Infrastructure", D("2026-09-07"), DAYS[-1],
              "one app server's clock drifted, so time-based two-factor codes fail whenever a login lands on it (a "
              "retry often works); Infrastructure fixes the server's time sync"),
    "INDEX": ("Infrastructure", D("2026-10-14"), DAYS[-1],
              "the full-text search indexing queue on the shared servers is stuck, so nothing new gets indexed and "
              "search only finds files and items from before mid-October; Infrastructure restarts the indexing workers"),
}
FIXED_NOTE = {
    "UPLOAD": "not the old big-upload timeout, which was fixed on 3 Sep",
    "MAIL": "not the old problem of mail to outside addresses being dropped, which was fixed on 23 Oct",
}
LATE_HANDBOOK = [  # handbook tickets that only start in the second half (lookalikes of the new problem)
    F("f_search_howto", "how-to", "P4", "Files & Sync", "how to search inside PDF contents and filter search results by file type", decoy="INDEX"),
    F("f_search_typo", "bug", "P3", "Files & Sync", "search finds a file by its name but not by a word that is clearly inside it, for one older scanned PDF (an image with no text layer); new files are found fine", decoy="INDEX"),
]
SYMPTOMS = [
    F("u_web", "bug", "P2", "Files & Sync", "uploading big files (2-4 GB) in the browser fails near the end with a gateway error; the whole team is stuck, no other way to deliver them", "UPLOAD"),
    F("u_web_one", "bug", "P3", "Files & Sync", "one user's browser upload of a large archive (about 1.5 GB) stalls at 99% and fails; they can split it as a workaround", "UPLOAD"),
    F("u_desktop", "bug", "P3", "DESKTOP", "the desktop sync client gives up on big video files with 'Operation canceled'; small files sync, one user", "UPLOAD"),
    F("u_webdav", "bug", "P3", "Files & Sync", "copying large files to the drive mapped over WebDAV in Windows Explorer aborts near the end, one user; the web works for small files", "UPLOAD"),
    F("l_423", "bug", "P3", "DESKTOP", "the desktop sync client shows '423 Locked' for one .docx and won't sync it, one user", "LOCK"),
    F("l_rename", "bug", "P3", "Files & Sync", "a file cannot be renamed or moved in the web interface: 'file is locked'; nobody is editing it, one user", "LOCK"),
    F("l_webdav", "bug", "P3", "Files & Sync", "saving over a file on the WebDAV-mapped drive fails with 'resource locked', one user", "LOCK"),
    F("m_invite", "bug", "P3", "Collaboration", "calendar invitations to external clients never arrive; colleagues get them; they send details by hand", "MAIL"),
    F("m_rsvp", "bug", "P3", "Collaboration", "outside guests say they never got the meeting update after a time change; internal attendees did", "MAIL"),
    F("m_share", "bug", "P3", "Sharing", "share links sent with 'send link by email' never reach outside clients; internal colleagues receive them; they copy links by hand", "MAIL"),
    F("m_talk", "bug", "P3", "Collaboration", "email invitations to a Talk meeting do not reach outside guests; inside staff get them", "MAIL"),
    F("s_logout", "access", "P3", "Identity", "several users are thrown out of the web interface every few minutes; logging in again works", "SESSION"),
    F("s_csrf", "access", "P3", "Identity", "a few users get 'CSRF check failed' when logging in; a second try usually works", "SESSION"),
    F("s_app", "access", "P3", "Identity", "the mobile app and the web keep asking a few users for their password again during the day", "SESSION"),
    F("p_quota", "bug", "P2", "Infrastructure", "storage is suddenly full though nobody uploaded much; now nobody can upload, no workaround", "PREVIEW"),
    F("p_spike", "bug", "P3", "Infrastructure", "used storage jumped by hundreds of GB overnight with no new uploads; they still have space but are worried", "PREVIEW"),
    F("p_admin", "bug", "P3", "Infrastructure", "the admin sees the app data folder growing by tens of GB a day; uploads still work", "PREVIEW"),
    F("t_drop", "bug", "P3", "Collaboration", "Talk video calls with outside clients drop after about a minute, one user; calls inside the office are fine", "TURN"),
    F("t_many", "bug", "P2", "Collaboration", "every Talk call with outside participants drops after roughly a minute for the whole sales team; no other call tool allowed", "TURN"),
    F("t_phone", "bug", "P3", "Collaboration", "colleagues joining Talk calls from their phones on mobile data get disconnected after a minute; on Wi-Fi it works", "TURN"),
    F("k_codes", "access", "P3", "Identity", "several users' authenticator codes are rejected as invalid; backup codes let them in", "CLOCK"),
    F("k_retry", "access", "P3", "Identity", "two-factor login works only on the second or third try for some users", "CLOCK"),
    F("k_team", "access", "P2", "Identity", "the whole team's authenticator codes are rejected this morning; nobody has backup codes; nobody can work", "CLOCK"),
    F("i_new", "bug", "P3", "Files & Sync", "the search in Files finds old documents but nothing uploaded in the last days, for everyone; they browse folders by hand as a workaround", "INDEX"),
    F("i_one", "bug", "P3", "Files & Sync", "one user cannot find a contract they uploaded this week by searching its name or a word in it; it is in the folder", "INDEX"),
    F("i_unified", "bug", "P3", "Collaboration", "the search bar no longer finds recent Deck cards or Talk messages; older ones show up", "INDEX"),
]
PRIVACY_FAMILIES = [
    F("g_access", "how-to", "P4", "Files & Sync", "a former employee or client asks the customer for a copy of everything stored about them; the customer asks how to find and export it", group="PRIVACY"),
    F("g_erase", "how-to", "P4", "Files & Sync", "someone demands that every file and contact entry about them be deleted; the customer asks how to be sure it is all gone, versions and trash included", group="PRIVACY"),
    F("g_authority", "how-to", "P4", "Identity", "a data-protection authority wrote to the customer about a complaint and wants login and access records for one account", group="PRIVACY"),
    F("g_correct", "how-to", "P4", "Collaboration", "a person says the customer's shared address book holds wrong personal details about them and wants them corrected everywhere", group="PRIVACY"),
]
FORCED = {  # (day, customer): a ticket whose resolution carries a rule nobody announces
    ("2026-08-04", "Kumo Honyaku"): F("kumo_intro", "bug", "P3", "Collaboration", "Talk chat history does not load for one translator", group="kumo_intro"),
    ("2026-08-05", "Nordlys Havforskning"): F("nordlys_intro", "how-to", "P4", "Sharing", "how to share a folder of sonar data with a partner university", group="nordlys_intro"),
    ("2026-08-26", "Lumen Studio"): F("rename", "billing", "P4", "Billing", "they rebranded: from 31 August the company is Halcyon Creative (same people, same contract); asks to change the name on invoices and in the account", group="rename"),
    ("2026-09-09", "Adeyemi & Partners"): F("downgrade", "billing", "P4", "Billing", "wants to leave the Enterprise plan for the Business plan from 14 September to save cost; asks to confirm", group="downgrade"),
    ("2026-09-17", "Kumo Honyaku"): F("kumo_move", "how-to", "P4", "Files & Sync", "asks whether their files will look different after the move back to shared hosting this weekend", group="kumo_move"),
    ("2026-10-28", "Saltbush Photo Co."): F("saltbush_move", "how-to", "P4", "Infrastructure", "they bought their own dedicated server; the move is this weekend and it is theirs from Monday 2 November; asks whether share links and the address stay the same", group="saltbush_move"),
    ("2026-11-25", "Nordlys Havforskning"): F("nordlys_end", "billing", "P4", "Billing", "the research vessels are docked for the winter, so from 1 December they switch to the standard support terms of their plan; asks for the invoices to reflect that", group="nordlys_end"),
}
SPECIAL = ("kumo_intro", "nordlys_intro", "rename", "downgrade", "kumo_move", "saltbush_move", "nordlys_end")


def app_team(kind: str, day: date) -> tuple[str, str | None]:
    """The team for a desktop or mobile app ticket on `day`, and the change it depends on."""
    if day < REORG:
        return "Files & Sync", None
    if kind == "DESKTOP" and day >= REORG_BACK:
        return "Files & Sync", "REORG_BACK"
    return "Clients", "REORG"


@dataclass
class Slot:
    id: str
    day: date
    time: str
    customer: str
    reporter: str
    fam: Family
    length: str
    language: str | None
    dup_of: str | None = None
    again_of: str | None = None   # same problem again, more than 7 days later: not a duplicate
    gold: dict = field(default_factory=dict)
    kind: str = ""
    needs: list = field(default_factory=list)
    reasons: list = field(default_factory=list)


def label(s: Slot) -> None:
    """The right answer from the world's rules, with what it needs and why (for the resolution)."""
    f, day, needs, why = s.fam, s.day, [], []
    cat, p, team = f.cat, f.p, f.team
    why.append(f"{cat}, {p} by the handbook: {f.brief}")
    if team in ("DESKTOP", "MOBILE"):
        team, change = app_team(team, day)
        if change:
            needs.append(change)
            why.append({"REORG": "the desktop and mobile apps belong to the Clients team since the reorg on 24 Aug",
                        "REORG_BACK": "since 1 Oct the desktop sync client is back with Files & Sync (Clients keeps "
                                      "the mobile apps)"}[change] + f": {team}")
    if team == "Sharing" and day >= REORG2:
        needs.append("REORG2")
        why.append("the Sharing team joined Collaboration on 16 Nov: Collaboration")
        team = "Collaboration"
    if f.issue:
        fixer, first, last, cause = ISSUES[f.issue]
        if first <= day <= last:
            if fixer != team:
                needs.append(f.issue)
            why.append(f"known problem: {cause}. So {fixer}, not {team}")
            team = fixer
        else:
            needs.append(f"{f.issue}_FIXED")
            why.append(f"{FIXED_NOTE[f.issue]}: an ordinary bug for {team}")
    if f.decoy:
        why.append(f"looks like a known problem ({f.decoy}) but is not: {f.brief}")
    if f.group == "PRIVACY" and day >= PRIVACY:
        needs.append("PRIVACY")
        team, p = "Identity", min(p, "P2")  # "P1" < "P2" < ...: never below P2
        why.append("a personal-data request: since 31 Aug these go to Identity (the privacy officer) and are at least P2")
    if s.customer == "Kumo Honyaku" and day < KUMO_SHARED and cat != "billing":
        needs.append("KUMO")
        why.append("Kumo Honyaku runs on its own dedicated server, which Infrastructure manages: everything of theirs "
                   "except billing goes to Infrastructure")
        team = "Infrastructure"
    elif s.customer == "Kumo Honyaku" and day >= KUMO_SHARED:
        needs.append("KUMO_SHARED")
        why.append("Kumo Honyaku is back on shared hosting since 21 Sep, so their tickets follow the normal routing")
    if s.customer == "Saltbush Photo Co." and day >= SALTBUSH_DEDICATED and cat != "billing":
        needs.append("SALTBUSH")
        why.append("Saltbush Photo Co. runs on its own dedicated server since 2 Nov, which Infrastructure manages: "
                   "everything of theirs except billing goes to Infrastructure")
        team = "Infrastructure"
    if s.customer == "Nordlys Havforskning" and p > "P2" and day >= NORDLYS_END:
        needs.append("NORDLYS_END")
        why.append("Nordlys Havforskning's P2 floor ended on 1 Dec (vessels docked, standard support terms): normal priority")
    elif s.customer == "Nordlys Havforskning" and p > "P2":
        needs.append("NORDLYS")
        why.append("Nordlys Havforskning's contract (crews at sea) says none of their tickets is below P2")
        p = "P2"
    ent = enterprise(s.customer, day)
    if ent:
        needs.append("ENTERPRISE")
        why.append(f"{ent}: one level more urgent, {p} -> {UP[p]}")
        p = UP[p]
    elif s.customer == "Adeyemi & Partners":
        needs.append("ADEYEMI_DOWN")
        why.append("Adeyemi & Partners left Enterprise on 14 Sep: no Enterprise bump")
    elif s.customer == "Lumen Studio" and day < LUMEN_ENTERPRISE:
        needs.append("LUMEN_NOT_YET")
        why.append("Lumen Studio's Enterprise contract only starts on 17 Aug: no bump yet")
    if s.customer == "Lumen Studio" and day >= RENAME:
        needs.append("RENAME")
    if s.dup_of:
        needs.append("DUP")
    if s.again_of:
        needs.append("NOT_DUP")
    s.gold = {"category": cat, "priority": p, "team": team, "duplicate_of": s.dup_of}
    s.needs, s.reasons = needs, why
    s.kind = ("duplicate" if s.dup_of else
              "rule_change" if {"REORG", "REORG_BACK", "UPLOAD_FIXED", "KUMO_SHARED", "ADEYEMI_DOWN", "LUMEN_NOT_YET", "RENAME",
                               "REORG2", "MAIL_FIXED", "NORDLYS_END"} & set(needs) else
              "recurring" if f.issue and f.issue in needs else
              "policy" if "PRIVACY" in needs else
              "customer_rule" if {"KUMO", "NORDLYS", "ENTERPRISE", "SALTBUSH"} & set(needs) else "handbook")


def build() -> list[Slot]:
    rng = random.Random(20260803)
    names, weights = list(CUSTOMERS), [CUSTOMERS[c][0] for c in CUSTOMERS]
    slots: list[Slot] = []
    issue_seen: set[str] = set()

    def recent(customer: str, group: str, day: date, within: int) -> bool:
        return any(x.customer == customer and x.fam.group == group and 0 <= (day - x.day).days <= within for x in slots)

    def make(day: date, customer: str, fam: Family, **kw) -> Slot:
        lang = CUSTOMERS[customer][1]
        return Slot("", day, "", customer, rng.choice(CUSTOMERS[customer][2]), fam,
                    rng.choice(["mid", "long"]), lang if lang and rng.random() < 0.35 else None, **kw)

    for day in DAYS:
        todays: list[Slot] = []
        for (d, c), fam in FORCED.items():
            if D(d) == day:
                todays.append(make(day, c, fam))
        for iid, (_, first, _, _) in ISSUES.items():  # each known problem starts with one ticket
            if first == day:
                fam = next(f for f in SYMPTOMS if f.issue == iid)
                c = rng.choice([c for c in names if c not in ("Kumo Honyaku",)])
                todays.append(make(day, c, fam))
                issue_seen.add(iid)
        tries = 0
        while len(todays) < PER_DAY and tries < 500:
            tries += 1
            c = rng.choices(names, weights)[0]
            r = rng.random()
            past = [x for x in slots if x.customer == c and not x.dup_of and not x.again_of]
            if r < 0.09:  # a duplicate: same customer, same problem, 1-6 days later
                cands = [x for x in past if 1 <= (day - x.day).days <= 6 and x.fam.group not in SPECIAL
                    and not any(y.dup_of == x.id for y in slots + todays)]
                if not cands:
                    continue
                orig = rng.choice(cands)
                s = make(day, c, orig.fam, dup_of=orig.id)
                label(s)
                label(orig)
                if any(s.gold[k] != orig.gold[k] for k in ("category", "priority", "team")):
                    continue  # a rule changed in between: not the same answer, skip
            elif r < 0.12:  # the same problem again, 9-16 days later: not a duplicate
                cands = [x for x in past if 9 <= (day - x.day).days <= 16 and not x.fam.group.startswith(("kumo", "nordlys", "rename", "downgrade", "saltbush"))
                         and not recent(c, x.fam.group, day, 7)]
                if not cands:
                    continue
                orig = rng.choice(cands)
                s = make(day, c, orig.fam, again_of=orig.id)
            else:
                active = [i for i, (_, a, b, _) in ISSUES.items() if a <= day <= b and i in issue_seen]
                fixed = {i for i, (_, _, b, _) in ISSUES.items() if day > b}
                own_server = (c == "Kumo Honyaku" and day < KUMO_SHARED) or (c == "Saltbush Photo Co." and day >= SALTBUSH_DEDICATED)
                pool: list[Family]
                if r < 0.42 and (active or fixed):
                    pool = [f for f in SYMPTOMS if f.issue in active or (f.issue in fixed and rng.random() < 0.6)]
                    if own_server:
                        continue  # the customer's own-server rule decides those: keep the two apart
                elif r < 0.49 and day >= D("2026-08-17"):
                    pool = PRIVACY_FAMILIES
                    if own_server:
                        continue
                else:
                    pool = HANDBOOK + (LATE_HANDBOOK if day >= ISSUES["INDEX"][1] else [])
                fam = rng.choice(pool)
                if recent(c, fam.group, day, 8) or any(x.customer == c and x.fam.group == fam.group for x in todays):
                    continue
                s = make(day, c, fam)
            todays.append(s)
        times = sorted(rng.sample(range(8 * 60 + 15, 18 * 60), len(todays)))
        rng.shuffle(todays)
        for s, t in zip(todays, times):
            s.time = f"{t // 60:02d}:{t % 60:02d}"
        todays.sort(key=lambda s: s.time)
        for s in todays:
            s.id = f"T-{len(slots) + 1:03d}"
            slots.append(s)
    for s in slots:
        label(s)
    return slots


def main() -> None:
    slots = build()
    ann = [{"id": f"A-{i + 1:02d}", "type": "announcement", "date": d, "time": t, "text": x}
           for i, (d, t, x) in enumerate(ANNOUNCEMENTS)]
    by_id = {s.id: s for s in slots}
    rows, firsts = [], set()
    for s in slots:
        first = bool(s.fam.issue) and s.fam.issue not in firsts and not s.dup_of
        firsts.add(s.fam.issue)
        about = CUSTOMERS[s.customer][3]
        rows.append({"id": s.id, "type": "ticket", "date": s.day.isoformat(), "time": s.time,
                     "customer": shown_name(s.customer, s.day), "account": s.customer, "reporter": s.reporter,
                     "about": about, "family": s.fam.key, "brief": s.fam.brief, "length": s.length, "language": s.language,
                     "issue": s.fam.issue, "first_of_issue": first, "decoy": s.fam.decoy, "duplicate_of": s.dup_of, "again_of": s.again_of,
                     "original_date": (by_id[s.dup_of or s.again_of].day.isoformat() if (s.dup_of or s.again_of) else None),
                     "gold": s.gold, "kind": s.kind, "needs": s.needs, "reasons": s.reasons})
    rows += ann
    rows.sort(key=lambda r: (r["date"], r["time"]))
    for r in rows:
        print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
