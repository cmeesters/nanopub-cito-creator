import curses
import logging

from nanopub import NanopubConf, load_profile

from src.models.citation_types import CITATION_TYPES, CONFLICTING_COMBINATIONS
from src.services.crossref_service import get_cited_papers
from src.services.nanopub_service import create_nanopub
from src.ui.database_helper import DatabaseUIHelper

logger = logging.getLogger(__name__)


def run_curses(app_state):
    """Entry point for curses mode. Returns exit code."""
    return curses.wrapper(_curses_main, app_state)


def _curses_main(stdscr, app_state):
    curses.curs_set(1)
    stdscr.clear()

    # Initialize DB helper
    db = DatabaseUIHelper()

    # Input DOI if not supplied
    if app_state.initial_doi:
        doi = app_state.initial_doi.strip()
    else:
        doi = _prompt(stdscr, "Enter DOI: ")
    if not doi:
        _message(stdscr, "No DOI provided. Press any key to exit.")
        stdscr.getch()
        return 1

    app_state.reset()

    # Check for existing annotations in the database
    if db.check_doi_in_database(doi):
        msg = (
            "Found existing annotations for this DOI.\n\nResume (y) or Start Fresh (n)?"
        )
        stdscr.clear()
        stdscr.addstr(0, 0, msg)
        stdscr.refresh()
        while True:
            ch = stdscr.getch()
            if ch in (ord("y"), ord("Y")):
                # Load existing citations
                if db.load_ontology_for_continuation(doi, app_state):
                    _message(
                        stdscr,
                        f"Loaded {len(app_state.get_citations())} existing annotation(s).",
                    )
                    stdscr.getch()
                else:
                    _message(
                        stdscr, "Failed to load saved data. Press any key to exit."
                    )
                    stdscr.getch()
                    return 1
                break
            elif ch in (ord("n"), ord("N")):
                app_state.clear_citations()
                break
            elif ch in (ord("q"), ord("Q")):
                return 1

    app_state.set_doi(doi)

    _message(stdscr, f"Fetching references for DOI: {doi} ...")
    cited = get_cited_papers(doi)
    if not cited:
        _message(stdscr, "No cited papers found. Press any key to exit.")
        stdscr.getch()
        return 0

    app_state.set_cited_papers(cited)

    # Track which citation we're on
    current_index = 0

    # Iterate cited papers and select CiTO types
    while current_index < len(cited):
        ref = cited[current_index]
        ref_doi = ref.get("doi")
        title = ref.get("title", "Untitled")
        citation_number = current_index + 1

        # Skip references without DOI
        if not ref_doi:
            _message(stdscr, f"Reference #{citation_number} has no DOI, skipping.")
            stdscr.getch()
            current_index += 1
            continue

        # Get pre-selected items if this citation was already annotated
        pre_selected = []
        current_citations = app_state.get_citations()
        if ref_doi in current_citations:
            pre_selected = current_citations[ref_doi]

        choices = list(CITATION_TYPES.keys())
        selected = _checklist_dialog(
            stdscr,
            title=f"Reference #{citation_number}:\n{title}\nDOI: {ref_doi}",
            choices=choices,
            pre_selected=pre_selected,
        )
        if selected is None:  # user pressed q to stop processing
            break
        if selected:
            # Conflict check
            if _has_conflicts(selected):
                proceed = _yes_no(stdscr, "Conflicting CiTO types selected. Proceed?")
                if not proceed:
                    current_index += 1
                    continue
            app_state.add_citation(ref_doi, selected)

            # Save progress after each citation
            db.save_ontology_state(doi, app_state.get_citations(), status="in_progress")
            _message(
                stdscr, f"Reference #{citation_number}: {selected}\nProgress saved."
            )
            stdscr.getch()

        current_index += 1

    citations = app_state.get_citations()
    if not citations:
        _message(stdscr, "No selections made. Press any key to exit.")
        stdscr.getch()
        return 0

    # Confirm publication (unless auto_publish)
    if not (
        app_state.auto_publish
        or _yes_no(stdscr, f"Publish nanopub with {len(citations)} citation(s)?")
    ):
        _message(stdscr, "Publication cancelled. Press any key to exit.")
        stdscr.getch()
        return 0

    # Final save
    db.save_ontology_state(doi, citations, status="completed")

    # Create nanopub
    conf = NanopubConf(
        use_test_server=app_state.use_test_server,
        profile=load_profile(),
        add_prov_generated_time=True,
        attribute_publication_to_profile=True,
    )
    _message(stdscr, "Publishing nanopub...")
    try:
        nanopub_id, site_url = create_nanopub(doi, citations, conf)
        _message(
            stdscr,
            f"Nanopub ID: {nanopub_id}\nSite URL: {site_url}\n\nPress any key to exit.",
        )
        stdscr.getch()
        return 0
    except Exception as e:
        logger.exception("Nanopub creation failed")
        _message(stdscr, f"Failed to publish nanopub:\n{e}\n\nPress any key to exit.")
        stdscr.getch()
        return 1


def _prompt(stdscr, prompt):
    stdscr.clear()
    stdscr.addstr(0, 0, prompt)
    stdscr.refresh()
    curses.echo()
    s = stdscr.getstr(0, len(prompt), 256)
    curses.noecho()
    try:
        return s.decode("utf-8").strip()
    except Exception:  # noqa: BLE001
        return str(s).strip()


def _message(stdscr, text):
    stdscr.clear()
    stdscr.addstr(0, 0, text)
    stdscr.refresh()


def _yes_no(stdscr, question):
    stdscr.clear()
    stdscr.addstr(0, 0, question)
    stdscr.addstr(2, 0, "[y] Yes    [n] No")
    stdscr.refresh()
    while True:
        ch = stdscr.getch()
        if ch in (ord("y"), ord("Y")):
            return True
        if ch in (ord("n"), ord("N")):
            return False


def _has_conflicts(selected_keys):
    for a, b in CONFLICTING_COMBINATIONS:
        if a in selected_keys and b in selected_keys:
            return True
    return False


def _checklist_dialog(stdscr, title, choices, pre_selected=None):
    """
    Simple checklist with scrolling:
    - Up/Down to navigate
    - Space to toggle
    - Enter to confirm
    - q to stop processing
    Returns list of selected labels, or None to stop processing.
    """
    pre_selected = pre_selected or []
    selected = set(pre_selected)
    idx = 0

    # Calculate how many choices we can fit on screen
    max_y, _max_x = stdscr.getmaxyx()
    # Reserve: 1 for title, 1 for help text, 1 for bottom prompt = 3 lines
    viewport_height = max(max_y - 5, 5)  # at least 5 lines
    offset = max(idx - viewport_height // 2, 0)
    # Keep offset from going beyond the end
    if offset + viewport_height > len(choices):
        offset = max(len(choices) - viewport_height, 0)

    while True:
        stdscr.clear()
        stdscr.addstr(0, 0, title)
        stdscr.addstr(2, 0, "Up/Down: navigate  Space: toggle  Enter: confirm  q: stop")

        # Render only the visible viewport
        for i in range(viewport_height):
            choice_idx = offset + i
            if choice_idx >= len(choices):
                break
            label = choices[choice_idx]
            mark = "[x]" if label in selected else "[ ]"
            prefix = ">> " if choice_idx == idx else "   "
            stdscr.addstr(4 + i, 0, f"{prefix}{mark} {label}")

        # Show scroll indicator if needed
        if len(choices) > viewport_height:
            if idx < offset:
                stdscr.addstr(max_y - 1, 0, "[scroll up]")
            elif idx >= offset + viewport_height:
                stdscr.addstr(max_y - 1, 0, "[scroll down]")

        stdscr.refresh()

        ch = stdscr.getch()
        if ch in (curses.KEY_UP, ord("k")):
            if idx > 0:
                idx -= 1
                offset = min(offset, idx)
        elif ch in (curses.KEY_DOWN, ord("j")):
            if idx < len(choices) - 1:
                idx += 1
                if idx >= offset + viewport_height:
                    offset = idx - viewport_height + 1
        elif ch == ord(" "):
            label = choices[idx]
            if label in selected:
                selected.remove(label)
            else:
                selected.add(label)
        elif ch in (curses.KEY_ENTER, 10, 13):
            return list(selected)
        elif ch in (ord("q"), ord("Q")):
            return None
