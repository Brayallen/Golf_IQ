"""Reusable, offline golf practice drills for data-driven coaching."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class PracticeDrill:
    """A complete, measurable practice activity independent of the UI."""

    drill_id: str
    name: str
    performance_category: str
    purpose: str
    equipment_required: tuple[str, ...]
    instructions: tuple[str, ...]
    suggested_repetitions_or_duration: str
    measurable_objective: str
    applicable_performance_patterns: tuple[str, ...]


DRILL_LIBRARY = (
    PracticeDrill(
        "fairway-lane",
        "Three-Lane Tee Gate",
        "Driving accuracy",
        "Build a repeatable start line while controlling tee-shot dispersion.",
        ("Driver or fairway wood", "Six alignment markers or tees"),
        (
            "Choose a safe target and mark a wide landing lane with two outer gates.",
            "Hit one ball through the center gate, then alternate between the left and right thirds.",
            "Use the same pre-shot routine and record each ball that finishes in the lane.",
        ),
        "Three sets of 10 tee shots",
        "Finish at least 7 of 10 balls in the chosen lane in the final set.",
        ("low fairway accuracy", "wide or inconsistent tee-shot dispersion"),
    ),
    PracticeDrill(
        "alignment-stick-routine",
        "Alignment Stick Start Line",
        "Alignment",
        "Check that feet, hips, shoulders, and clubface are aimed consistently.",
        ("Alignment stick or spare club", "Range balls"),
        (
            "Place one stick on the ground along the target line and a second parallel to it for your feet.",
            "Set up without a stick, then step back and compare your aim with the target line.",
            "Hit a small set of shots, resetting your alignment before every ball.",
        ),
        "Three sets of 8 shots",
        "Correctly align to the selected target on at least 7 of 8 final-set shots.",
        ("left- or right-side miss pattern", "inconsistent start lines"),
    ),
    PracticeDrill(
        "clubface-start-line",
        "Clubface Start-Line Gate",
        "Clubface control",
        "Train awareness of the initial start direction without assuming a particular swing fault.",
        ("Two tees", "Short iron and range balls"),
        (
            "Place two tees just wider than a ball, a few feet in front of the hitting area.",
            "Choose a target line and make half-swings through the tee gate.",
            "Record whether each ball starts left, through, or right of the gate; adjust setup and face feel one variable at a time.",
        ),
        "Three sets of 8 half-swings",
        "Start at least 6 of 8 final-set shots through the gate.",
        ("repeated left- or right-side misses", "push, pull, slice, hook, fade, or draw recorded"),
    ),
    PracticeDrill(
        "swing-path-window",
        "Swing-Path Window",
        "Swing path",
        "Explore a repeatable delivery direction using a safe visual corridor.",
        ("Two headcovers or soft alignment markers", "Mid-iron", "Range balls"),
        (
            "Set two soft markers outside the clubhead path to make a generous corridor.",
            "Make slow rehearsal swings through the corridor before hitting a ball.",
            "Hit controlled shots and note start direction and curvature; move the markers only if the corridor is safe.",
        ),
        "Two sets of 8 controlled shots",
        "Complete 6 of 8 final-set swings without contacting a marker and record the observed flight.",
        ("persistent side misses", "recorded push, pull, slice, hook, fade, or draw"),
    ),
    PracticeDrill(
        "approach-targets",
        "Nine-Target Approach Practice",
        "Approach-shot accuracy",
        "Improve target selection and dispersion control with approach clubs.",
        ("Three visible targets or landing zones", "Wedges and irons", "Range balls"),
        (
            "Select near, middle, and far targets that suit the clubs available.",
            "Rotate clubs and targets rather than hitting every ball to one target.",
            "Record whether each shot finishes short, on target, or long of its intended zone.",
        ),
        "Three rounds of 9 shots",
        "Finish at least 5 of 9 shots in their intended landing zones in the final round.",
        ("low greens in regulation", "left, right, short, or long approach misses"),
    ),
    PracticeDrill(
        "iron-contact-line",
        "Iron Contact Line",
        "Iron contact",
        "Practice centered contact and a consistent low point with irons.",
        ("Short or mid-iron", "Line of turf or a line drawn in practice sand", "Range balls"),
        (
            "Mark a line perpendicular to the target, with balls positioned just ahead of it.",
            "Make compact swings and brush the turf on the target side of the line.",
            "Progress to full swings only while contact remains controlled.",
        ),
        "Three sets of 6 balls",
        "Make target-side contact on at least 5 of 6 balls in the final set.",
        ("low greens in regulation", "inconsistent iron contact"),
    ),
    PracticeDrill(
        "carry-distance-ladder",
        "Carry-Distance Ladder",
        "Distance control",
        "Calibrate carry distances and improve short-versus-long control.",
        ("Three wedges or scoring irons", "Range targets or marked landing zones"),
        (
            "Choose three safe carry targets at progressively longer distances.",
            "Hit one ball to each target, rotating clubs and swing lengths.",
            "Record the landing zone and club so future choices use observed carry rather than guesswork.",
        ),
        "Three cycles through 3 targets",
        "Land at least 6 of 9 shots within one target zone of the intended carry.",
        ("frequent short or long approach misses", "inconsistent approach distance"),
    ),
    PracticeDrill(
        "club-selection-carry-check",
        "Club Selection and Carry Check",
        "Distance control",
        "Compare observed carry with target distance to improve approach-club selection.",
        ("Two or three irons or wedges", "Range targets with known distances", "Range balls"),
        (
            "Choose a safe target with a known distance and note the expected carry for two candidate clubs.",
            "Hit three shots with each club using the same target and record carry and finish relative to the target.",
            "Use the observed results, lie, and conditions to choose a club for the next similar shot.",
        ),
        "Three sets of 6 shots",
        "Select the club that finishes closest to the target on at least 4 of 6 final-set shots.",
        ("frequent long or short approach misses", "uncertain approach-club selection"),
    ),
    PracticeDrill(
        "lag-putt-ladder",
        "Lag-Putt Distance Ladder",
        "Lag putting",
        "Improve pace control on long putts to reduce the chance of a three-putt.",
        ("Putter", "Three balls", "Putting green"),
        (
            "Choose three starting distances and a safe target hole.",
            "Putt each ball, aiming to finish inside a circle about 3 feet from the hole.",
            "Repeat from the same spots and track balls left inside the circle.",
        ),
        "Three rounds from 20, 30, and 40 feet",
        "Finish at least 7 of 9 putts inside the 3-foot circle.",
        ("more than 2.0 putts per hole", "frequent three-putts", "weak long-putt pace control"),
    ),
    PracticeDrill(
        "short-putt-gate",
        "Short-Putt Gate",
        "Short putting",
        "Build a repeatable start line and routine on short putts.",
        ("Putter", "Two tees", "Putting green"),
        (
            "Set two tees slightly wider than the putter head on the intended start line.",
            "Putt from 3, 5, and 6 feet, resetting your routine between balls.",
            "Track makes and whether each ball passed cleanly through the gate.",
        ),
        "Three sets of 10 putts",
        "Make at least 7 of 10 putts from 5 feet in the final set.",
        ("more than 2.0 putts per hole", "short-putt misses"),
    ),
    PracticeDrill(
        "chip-landing-circle",
        "Chip Landing Circle",
        "Chipping",
        "Control landing spot and first bounce from common greenside lies.",
        ("One wedge", "Three balls", "Towel or landing marker", "Practice green"),
        (
            "Choose a safe landing circle on the green and a nearby hole.",
            "Hit three chips from the same lie, aiming for the landing circle rather than the hole.",
            "Repeat from a different lie and note how the first bounce changes.",
        ),
        "Three sets of 3 balls from 3 lies",
        "Land at least 6 of 9 chips in the chosen circle.",
        ("low up-and-down success", "inconsistent chip landing spots"),
    ),
    PracticeDrill(
        "pitch-distance-ladder",
        "Pitching Distance Ladder",
        "Pitching",
        "Develop distance control on higher, softer short-game shots.",
        ("Pitching wedge or sand wedge", "Three balls", "Short-game practice area"),
        (
            "Select three safe landing zones at increasing distances.",
            "Use the same setup and vary swing length to reach each zone.",
            "Record the landing result and adjust the next swing using observed carry.",
        ),
        "Three cycles through 3 landing zones",
        "Land at least 6 of 9 pitches in or beside their intended zones.",
        ("low up-and-down success", "short-game distance control"),
    ),
    PracticeDrill(
        "up-and-down-challenge",
        "Up-and-Down Challenge",
        "Short game",
        "Practice the complete chip-or-pitch plus putt sequence under simple scoring.",
        ("Wedge", "Putter", "Nine varied lies around a practice green"),
        (
            "Play one ball from each of nine lies, choosing a safe landing spot.",
            "Finish each ball by putting out, and record whether the sequence took two strokes or fewer.",
            "Repeat the weakest lie type with a different landing spot or club.",
        ),
        "Two rounds of 9 lies",
        "Complete at least 5 of 9 up-and-downs in the second round.",
        ("up-and-down success below threshold", "short-game recovery practice"),
    ),
    PracticeDrill(
        "bunker-entry-line",
        "Bunker Entry-Line Drill",
        "Bunker play",
        "Practice a consistent entry point in the sand and predictable splash.",
        ("Sand wedge", "Bunker rake", "Bunker"),
        (
            "Draw a line in the sand and place a ball just ahead of it.",
            "Make short swings that enter the sand on the target side of the line.",
            "Progress to balls, aiming for a safe landing area after the same entry point.",
        ),
        "Three sets of 5 shots",
        "Enter the sand within 2 inches of the line on at least 4 of 5 final-set shots.",
        ("low sand-save percentage", "inconsistent bunker entry point"),
    ),
    PracticeDrill(
        "bunker-distance-zones",
        "Bunker Landing-Zone Ladder",
        "Bunker play",
        "Control bunker-shot carry and rollout to different safe landing zones.",
        ("Sand wedge", "Three landing markers", "Bunker"),
        (
            "Choose short, medium, and long landing zones that avoid the bunker edge.",
            "Hit one shot to each zone, changing swing length while keeping the entry point controlled.",
            "Record which zone each ball reaches and adjust the next swing.",
        ),
        "Three cycles through 3 landing zones",
        "Land at least 6 of 9 shots in or beside the intended zone.",
        ("low sand-save percentage", "bunker distance-control difficulty"),
    ),
    PracticeDrill(
        "dispersion-corridor",
        "Safe-Target Dispersion Corridor",
        "Penalty reduction",
        "Practice controlling shot dispersion around a wide, safe target corridor.",
        ("A reliable tee club", "Two visible safe targets", "Range balls"),
        (
            "Choose a wide corridor with no nearby hazards and a clear bailout side.",
            "Hit ten shots using the club and routine intended for the course.",
            "Record the start line and finish side; repeat using a wider target if misses cluster outside the corridor.",
        ),
        "Two sets of 10 shots",
        "Finish at least 8 of 10 second-set shots inside the safe corridor.",
        ("penalty strokes above threshold", "wide tee-shot dispersion"),
    ),
    PracticeDrill(
        "course-management-options",
        "Two-Target Decision Routine",
        "Course management",
        "Practice choosing a target that accounts for dispersion and visible trouble.",
        ("Golf course or range with visible targets", "Scorecard or practice notes"),
        (
            "Before each shot, identify the aggressive target and the safer target.",
            "Choose the safer target when the aggressive line brings a penalty area into your normal miss pattern.",
            "Record the chosen target and whether the shot stayed in the intended safe area.",
        ),
        "Use for 9 consecutive course decisions or 15 range shots",
        "Make and record a target decision before every shot; finish at least 7 of 9 or 12 of 15 inside the chosen safe area.",
        ("penalty strokes above threshold", "trouble on one side of the intended line"),
    ),
)

DRILLS_BY_ID = {drill.drill_id: drill for drill in DRILL_LIBRARY}


def get_drill(drill_id: str) -> dict[str, Any]:
    """Return one drill as serializable data, failing explicitly for bad IDs."""
    try:
        return asdict(DRILLS_BY_ID[drill_id])
    except KeyError as exc:
        raise ValueError(f"Unknown practice drill: {drill_id}") from exc


def get_drills(drill_ids: tuple[str, ...]) -> list[dict[str, Any]]:
    """Return drills in the requested deterministic order."""
    return [get_drill(drill_id) for drill_id in drill_ids]
