"""
3D Dots and Boxes
Stage 1: Lattice data model and automated tests

Stage 1 contains no Tkinter graphics. It builds and validates the
underlying points, edges, faces, cubes, ownership and scoring logic.

Coordinate convention
---------------------
x: left/right
y: up/down
z: front/back

A lattice described as 2 x 2 x 2 contains two cells along each axis,
which means it contains 3 x 3 x 3 = 27 lattice points.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Set, Tuple
import unittest
import math
import tkinter as tk

# ----------------------------------------------------------------------
# Type aliases
# ----------------------------------------------------------------------

Point3D = Tuple[int, int, int]
EdgeKey = Tuple[Point3D, Point3D]
FaceKey = Tuple[Point3D, Point3D, Point3D, Point3D]
CubeKey = Tuple[int, int, int]




@dataclass(frozen=True)
class ScoringRules:
    """
    Configurable scoring rules for cube-face ownership.

    cube_values contains the total cube value for owning:

        index 0: zero faces
        index 1: one face
        ...
        index 6: all six faces

    The default progression is:

        0 faces = 0 points
        1 face  = 0 points
        2 faces = 0 points
        3 faces = 0 points
        4 faces = 1 point
        5 faces = 2 points
        6 faces = 3 points

    The model awards only the increase between the player's previously
    credited value and the new total value.
    """

    cube_values: Tuple[
        int,
        int,
        int,
        int,
        int,
        int,
        int,
    ] = (
        0,
        0,
        0,
        0,
        1,
        2,
        3,
    )

    extra_turn_for_score: bool = True

    def __post_init__(
        self,
    ) -> None:
        """
        Validate the complete scoring table when rules are created.
        """
        if len(self.cube_values) != 7:
            raise ValueError(
                "cube_values must contain exactly seven values, "
                "covering zero through six owned faces."
            )

        if any(
            isinstance(value, bool)
            or not isinstance(value, int)
            for value in self.cube_values
        ):
            raise TypeError(
                "Every cube score value must be an integer."
            )

        if any(
            value < 0
            for value in self.cube_values
        ):
            raise ValueError(
                "Cube score values cannot be negative."
            )

        if self.cube_values[0] != 0:
            raise ValueError(
                "Owning zero faces must have a value of zero."
            )

        if any(
            later < earlier
            for earlier, later in zip(
                self.cube_values,
                self.cube_values[1:],
            )
        ):
            raise ValueError(
                "cube_values must not decrease as face ownership "
                "increases."
            )

    def value_for_faces(
        self,
        owned_faces: int,
    ) -> int:
        """
        Return the total value for owning the specified number of faces.
        """
        if (
            isinstance(owned_faces, bool)
            or not isinstance(
                owned_faces,
                int,
            )
        ):
            raise TypeError(
                "Owned-face count must be an integer."
            )

        if not 0 <= owned_faces <= 6:
            raise ValueError(
                "Owned-face count must be between zero and six."
            )

        return self.cube_values[
            owned_faces
        ]

    def increment(
        self,
        old_owned_faces: int,
        new_owned_faces: int,
    ) -> int:
        """
        Return the score increase from one ownership level to another.
        """
        if new_owned_faces < old_owned_faces:
            raise ValueError(
                "Owned-face count cannot decrease."
            )

        return (
            self.value_for_faces(
                new_owned_faces
            )
            - self.value_for_faces(
                old_owned_faces
            )
        )

    @property
    def first_scoring_face_count(
        self,
    ) -> Optional[int]:
        """
        Return the first number of owned faces that has positive value.

        Return None if the scoring table awards no cube points.
        """
        for face_count, value in enumerate(
            self.cube_values
        ):
            if value > 0:
                return face_count

        return None

    @property
    def maximum_cube_value(
        self,
    ) -> int:
        return self.cube_values[-1]

DEFAULT_SCORING_RULES = ScoringRules(
    cube_values=(
        0,
        0,
        0,
        0,
        1,
        2,
        3,
    ),
    extra_turn_for_score=True,
)








# ----------------------------------------------------------------------
# Helper functions
# ----------------------------------------------------------------------


def distance_to_line_segment(
    point_x: float,
    point_y: float,
    start_x: float,
    start_y: float,
    end_x: float,
    end_y: float,
) -> Tuple[float, float]:
    """
    Calculate the shortest distance between a 2D point and a line
    segment.

    Returns:
        distance:
            Shortest distance in screen pixels.

        position:
            Position of the nearest point along the segment, where
            0.0 is the start and 1.0 is the end.
    """
    segment_x = end_x - start_x
    segment_y = end_y - start_y

    segment_length_squared = (
        segment_x * segment_x
        + segment_y * segment_y
    )

    # A projected edge should not normally have zero length, but this
    # guard prevents division by zero in an extreme camera view.
    if segment_length_squared <= 0.000001:
        distance = math.hypot(
            point_x - start_x,
            point_y - start_y,
        )

        return distance, 0.0

    position = (
        (
            (point_x - start_x) * segment_x
            + (point_y - start_y) * segment_y
        )
        / segment_length_squared
    )

    # Restrict the nearest position to the actual line segment.
    position = max(
        0.0,
        min(1.0, position),
    )

    nearest_x = (
        start_x + position * segment_x
    )

    nearest_y = (
        start_y + position * segment_y
    )

    distance = math.hypot(
        point_x - nearest_x,
        point_y - nearest_y,
    )

    return distance, position


def choose_computer_edge(
    board: Lattice3D,
) -> Optional[EdgeKey]:
    """
    Choose a deterministic computer move.

    Priority:
    1. Complete as many faces as possible.
    2. Expose as few three-sided faces as possible.
    3. Use edge-key order to make tests repeatable.
    """
    available_edges = sorted(
        board.available_edges()
    )

    if not available_edges:
        return None

    def move_rank(
        edge_key: EdgeKey,
    ) -> Tuple[int, int, EdgeKey]:
        completed_faces = 0
        exposed_faces = 0

        for face_key in (
            board.edges[edge_key].face_keys
        ):
            face = board.faces[face_key]

            claimed_count = sum(
                board.edges[
                    face_edge_key
                ].is_claimed
                for face_edge_key
                in face.edge_keys
            )

            # The candidate edge is currently unclaimed.
            # Three claimed boundary edges means this move
            # completes the face.
            if claimed_count == 3:
                completed_faces += 1

            # Two claimed boundary edges means this move
            # creates a three-sided face for the opponent.
            elif claimed_count == 2:
                exposed_faces += 1

        return (
            -completed_faces,
            exposed_faces,
            edge_key,
        )

    return min(
        available_edges,
        key=move_rank,
    )

def canonical_edge(point_a: Point3D, point_b: Point3D) -> EdgeKey:
    """
    Return an edge in a consistent order.

    For example:

        ((1, 0, 0), (0, 0, 0))

    becomes:

        ((0, 0, 0), (1, 0, 0))

    This prevents the same edge being stored twice in opposite directions.
    """
    if point_a == point_b:
        raise ValueError("An edge must connect two different points.")

    return tuple(sorted((point_a, point_b)))  # type: ignore[return-value]


def canonical_face(points: Iterable[Point3D]) -> FaceKey:
    """
    Return the four points of a face in a consistent sorted order.

    The order is suitable for dictionary lookup. Later, when faces are
    rendered as polygons, we will separately retain a drawing order.
    """
    points_tuple = tuple(points)

    if len(points_tuple) != 4:
        raise ValueError("A square face must contain exactly four points.")

    if len(set(points_tuple)) != 4:
        raise ValueError("A square face must contain four different points.")

    return tuple(sorted(points_tuple))  # type: ignore[return-value]


def points_are_adjacent(point_a: Point3D, point_b: Point3D) -> bool:
    """
    Return True when two points differ by exactly one unit on one axis
    and are equal on the other two axes.
    """
    differences = [
        abs(point_a[0] - point_b[0]),
        abs(point_a[1] - point_b[1]),
        abs(point_a[2] - point_b[2]),
    ]

    return sorted(differences) == [0, 0, 1]


def opposite_vertices_to_face_key(
    point_a: Point3D,
    point_b: Point3D,
) -> FaceKey:
    """
    Return the unit face whose opposite corners are point_a and point_b.

    Valid opposite corners differ by one unit on exactly two axes and
    are equal on the remaining axis.
    """
    differences = tuple(
        abs(point_a[index] - point_b[index])
        for index in range(3)
    )

    if sorted(differences) != [0, 1, 1]:
        raise ValueError(
            "Two selections must be diagonally opposite vertices of "
            "one unit face."
        )

    fixed_axis = differences.index(0)

    varying_axes = [
        index
        for index, difference in enumerate(differences)
        if difference == 1
    ]

    lower = tuple(
        min(point_a[index], point_b[index])
        for index in range(3)
    )

    upper = tuple(
        max(point_a[index], point_b[index])
        for index in range(3)
    )

    points: List[Point3D] = []

    for first_high in (False, True):
        for second_high in (False, True):
            coordinates = list(lower)

            coordinates[fixed_axis] = (
                point_a[fixed_axis]
            )

            coordinates[varying_axes[0]] = (
                upper[varying_axes[0]]
                if first_high
                else lower[varying_axes[0]]
            )

            coordinates[varying_axes[1]] = (
                upper[varying_axes[1]]
                if second_high
                else lower[varying_axes[1]]
            )

            points.append(
                tuple(coordinates)
            )

    return canonical_face(points)


# ----------------------------------------------------------------------
# Data classes
# ----------------------------------------------------------------------

@dataclass(frozen=True)
class LatticePoint:
    """
    A point in the 3D lattice.
    """

    position: Point3D

    @property
    def x(self) -> int:
        return self.position[0]

    @property
    def y(self) -> int:
        return self.position[1]

    @property
    def z(self) -> int:
        return self.position[2]


@dataclass
class Edge:
    """
    A selectable edge between two adjacent lattice points.

    owner is:
        None      edge has not been claimed
        "human"   edge belongs to the human player
        "computer" edge belongs to the computer player
    """

    key: EdgeKey
    axis: str
    owner: Optional[str] = None
    face_keys: Set[FaceKey] = field(default_factory=set)

    @property
    def point_a(self) -> Point3D:
        return self.key[0]

    @property
    def point_b(self) -> Point3D:
        return self.key[1]

    @property
    def is_claimed(self) -> bool:
        return self.owner is not None


@dataclass
class Face:
    """
    A square face bounded by four edges.

    plane is one of:
        "XY" - constant z
        "XZ" - constant y
        "YZ" - constant x
    """

    key: FaceKey

    # Points in perimeter order, useful for later polygon rendering.
    ordered_points: Tuple[Point3D, Point3D, Point3D, Point3D]

    edge_keys: Tuple[EdgeKey, EdgeKey, EdgeKey, EdgeKey]
    plane: str
    owner: Optional[str] = None
    cube_keys: Set[CubeKey] = field(default_factory=set)

    @property
    def is_claimed(self) -> bool:
        return self.owner is not None


@dataclass
class Cube:
    """
    One unit cube within the lattice.
    """

    key: CubeKey
    corner_points: Tuple[
        Point3D,
        Point3D,
        Point3D,
        Point3D,
        Point3D,
        Point3D,
        Point3D,
        Point3D,
    ]
    face_keys: Tuple[
        FaceKey,
        FaceKey,
        FaceKey,
        FaceKey,
        FaceKey,
        FaceKey,
    ]



@dataclass
class MoveResult:
    """
    Result of claiming one face.

    points_added is the actual score increase awarded by the move.

    increased_cubes contains each cube whose credited value increased.
    A shared internal face can increase two adjacent cubes.

    Compatibility properties retain the names used by earlier stages.
    """

    player: str
    face_key: FaceKey

    affected_cubes: List[
        CubeKey
    ]

    increased_cubes: List[
        CubeKey
    ]

    points_added: int

    cube_point_increases: Dict[
        CubeKey,
        int,
    ] = field(
        default_factory=dict
    )

    @property
    def completed_cubes(
        self,
    ) -> List[CubeKey]:
        """
        Compatibility name retained for earlier interface and tests.

        In Stage 8A these are cubes whose score value increased, rather
        than cubes that necessarily became complete.
        """
        return list(
            self.increased_cubes
        )

    @property
    def cubes_scored(
        self,
    ) -> int:
        """
        Compatibility property.

        Return the actual points awarded, not merely the number of cubes
        affected.
        """
        return self.points_added

    @property
    def scoring_cube_count(
        self,
    ) -> int:
        """
        Return the number of cubes whose values increased.
        """
        return len(
            self.increased_cubes
        )

    @property
    def earns_extra_turn(
        self,
    ) -> bool:
        """
        This compatibility property assumes scoring grants an extra turn.

        Lattice3D.move_earns_extra_turn() applies the active configurable
        rule and should be used by the turn-handling interface.
        """
        return self.points_added > 0


# ----------------------------------------------------------------------
# Stage 2: 3D camera and projection
# ----------------------------------------------------------------------

@dataclass(frozen=True)
class ProjectedPoint:
    """
    The 2D screen position produced from a 3D lattice point.

    depth is retained so that distant objects can be drawn before
    nearer objects.
    """

    screen_x: float
    screen_y: float
    depth: float

@dataclass(frozen=True)
class CubeDisplayStatus:
    """
    Display information for one cube-centre badge.
    """

    cube_key: CubeKey

    human_faces: int
    computer_faces: int
    unclaimed_faces: int

    human_value: int
    computer_value: int

    owner: Optional[str]

    is_contested: bool
    is_tied: bool

    preview_player: Optional[str] = None
    preview_points: int = 0

    @property
    def label_text(
        self,
    ) -> str:
        """
        Return the compact badge text.
        """
        return (
            f"H{self.human_faces} "
            f"C{self.computer_faces} "
            f"U{self.unclaimed_faces}"
        )

    @property
    def value_text(
        self,
    ) -> str:
        """
        Return current point values for the second badge line.
        """
        return (
            f"{self.human_value}pt | "
            f"{self.computer_value}pt"
        )

@dataclass(frozen=True)
class EdgeCandidate:
    """
    One projected edge close enough to the mouse pointer to be a
    possible selection.
    """

    edge_key: EdgeKey
    distance: float
    depth: float
    segment_position: float

class Camera3D:
    """
    Converts lattice coordinates into 2D Canvas coordinates.

    Camera changes are kept here rather than directly in the Tkinter
    event handlers. This allows rotation, zooming, resetting and axis
    snapping to be tested without opening a window.
    """

    DEFAULT_ROTATION_X = -25.0
    DEFAULT_ROTATION_Y = 35.0
    DEFAULT_ROTATION_Z = 0.0
    DEFAULT_ZOOM = 150.0
    DEFAULT_PERSPECTIVE = 0.12

    MIN_ZOOM = 45.0
    MAX_ZOOM = 240.0

    ORBIT_SENSITIVITY = 0.45
    ROLL_SENSITIVITY = 0.55
    WHEEL_ZOOM_FACTOR = 1.10

    def __init__(
        self,
        rotation_x: float = DEFAULT_ROTATION_X,
        rotation_y: float = DEFAULT_ROTATION_Y,
        rotation_z: float = DEFAULT_ROTATION_Z,
        zoom: float = DEFAULT_ZOOM,
        perspective: float = DEFAULT_PERSPECTIVE,
    ) -> None:
        self.rotation_x = self.normalize_angle(rotation_x)
        self.rotation_y = self.normalize_angle(rotation_y)
        self.rotation_z = self.normalize_angle(rotation_z)

        self.perspective = float(perspective)
        self.zoom = self.clamp_zoom(zoom)

    # ------------------------------------------------------------------
    # Camera controls
    # ------------------------------------------------------------------

    @staticmethod
    def normalize_angle(angle_degrees: float) -> float:
        """
        Return an equivalent angle in the range:

            -180 <= angle < 180
        """
        return (
            float(angle_degrees) + 180.0
        ) % 360.0 - 180.0

    @classmethod
    def clamp_zoom(cls, zoom: float) -> float:
        """
        Keep zoom within the safe display limits.
        """
        return max(
            cls.MIN_ZOOM,
            min(cls.MAX_ZOOM, float(zoom)),
        )

    def orbit(
        self,
        delta_x: float,
        delta_y: float,
        sensitivity: Optional[float] = None,
    ) -> Tuple[float, float, float]:
        """
        Apply a left-mouse drag.

        Horizontal movement rotates around Y.
        Vertical movement rotates around X.
        """
        scale = (
            self.ORBIT_SENSITIVITY
            if sensitivity is None
            else float(sensitivity)
        )

        self.rotation_y = self.normalize_angle(
            self.rotation_y
            + float(delta_x) * scale
        )

        self.rotation_x = self.normalize_angle(
            self.rotation_x
            + float(delta_y) * scale
        )

        return self.rotation

    def roll(
        self,
        delta_x: float,
        sensitivity: Optional[float] = None,
    ) -> Tuple[float, float, float]:
        """
        Apply a right-mouse drag around the Z axis.
        """
        scale = (
            self.ROLL_SENSITIVITY
            if sensitivity is None
            else float(sensitivity)
        )

        self.rotation_z = self.normalize_angle(
            self.rotation_z
            + float(delta_x) * scale
        )

        return self.rotation

    def set_zoom(self, zoom: float) -> float:
        """
        Set the zoom while applying the safe limits.
        """
        self.zoom = self.clamp_zoom(zoom)
        return self.zoom

    def zoom_by_steps(self, steps: float) -> float:
        """
        Zoom by mouse-wheel steps.

        Positive values zoom in.
        Negative values zoom out.
        """
        factor = (
            self.WHEEL_ZOOM_FACTOR
            ** float(steps)
        )

        return self.set_zoom(
            self.zoom * factor
        )

    def reset(self) -> None:
        """
        Restore the default isometric-style camera.
        """
        self.rotation_x = self.DEFAULT_ROTATION_X
        self.rotation_y = self.DEFAULT_ROTATION_Y
        self.rotation_z = self.DEFAULT_ROTATION_Z
        self.zoom = self.DEFAULT_ZOOM
        self.perspective = self.DEFAULT_PERSPECTIVE

    def snap_to_axis(
        self,
        axis: str,
    ) -> Tuple[float, float, float]:
        """
        Snap to a view looking along the selected axis.
        """
        axis = axis.upper()

        views = {
            "X": (0.0, 90.0, 0.0),
            "Y": (-90.0, 0.0, 0.0),
            "Z": (0.0, 0.0, 0.0),
        }

        if axis not in views:
            raise ValueError(
                "Axis must be 'X', 'Y' or 'Z'."
            )

        (
            self.rotation_x,
            self.rotation_y,
            self.rotation_z,
        ) = views[axis]

        return self.rotation

    @property
    def rotation(
        self,
    ) -> Tuple[float, float, float]:
        return (
            self.rotation_x,
            self.rotation_y,
            self.rotation_z,
        )

    @staticmethod
    def wheel_steps_from_values(
        delta: float = 0.0,
        button_number: Optional[int] = None,
    ) -> float:
        """
        Convert platform-specific mouse-wheel data to zoom steps.

        Windows usually reports multiples of 120.
        macOS may report small signed values.
        Linux/X11 uses mouse buttons 4 and 5.
        """
        if delta:
            delta = float(delta)

            if abs(delta) >= 120.0:
                return delta / 120.0

            return 1.0 if delta > 0.0 else -1.0

        if button_number == 4:
            return 1.0

        if button_number == 5:
            return -1.0

        return 0.0

    # ------------------------------------------------------------------
    # 3D rotation
    # ------------------------------------------------------------------

    @staticmethod
    def _rotate_x(
        x: float,
        y: float,
        z: float,
        angle_degrees: float,
    ) -> Tuple[float, float, float]:
        angle = math.radians(angle_degrees)
        cosine = math.cos(angle)
        sine = math.sin(angle)

        rotated_y = y * cosine - z * sine
        rotated_z = y * sine + z * cosine

        return x, rotated_y, rotated_z

    @staticmethod
    def _rotate_y(
        x: float,
        y: float,
        z: float,
        angle_degrees: float,
    ) -> Tuple[float, float, float]:
        angle = math.radians(angle_degrees)
        cosine = math.cos(angle)
        sine = math.sin(angle)

        rotated_x = x * cosine + z * sine
        rotated_z = -x * sine + z * cosine

        return rotated_x, y, rotated_z

    @staticmethod
    def _rotate_z(
        x: float,
        y: float,
        z: float,
        angle_degrees: float,
    ) -> Tuple[float, float, float]:
        angle = math.radians(angle_degrees)
        cosine = math.cos(angle)
        sine = math.sin(angle)

        rotated_x = x * cosine - y * sine
        rotated_y = x * sine + y * cosine

        return rotated_x, rotated_y, z

    def rotate_point(
        self,
        point: Tuple[float, float, float],
    ) -> Tuple[float, float, float]:
        """
        Apply the camera's X, Y and Z rotations.
        """
        x, y, z = point

        x, y, z = self._rotate_x(
            x,
            y,
            z,
            self.rotation_x,
        )

        x, y, z = self._rotate_y(
            x,
            y,
            z,
            self.rotation_y,
        )

        x, y, z = self._rotate_z(
            x,
            y,
            z,
            self.rotation_z,
        )

        return x, y, z

    # ------------------------------------------------------------------
    # Projection
    # ------------------------------------------------------------------

    @staticmethod
    def centre_lattice_point(
        point: Point3D,
        x_cells: int,
        y_cells: int,
        z_cells: int,
    ) -> Tuple[float, float, float]:
        """
        Move the centre of the lattice to the origin.
        """
        return (
            point[0] - x_cells / 2.0,
            point[1] - y_cells / 2.0,
            point[2] - z_cells / 2.0,
        )

    def project(
        self,
        point: Point3D,
        board_dimensions: Tuple[int, int, int],
        canvas_width: int,
        canvas_height: int,
    ) -> ProjectedPoint:
        """
        Convert one lattice point to a Canvas position.
        """
        x_cells, y_cells, z_cells = (
            board_dimensions
        )

        centred_point = self.centre_lattice_point(
            point,
            x_cells,
            y_cells,
            z_cells,
        )

        (
            rotated_x,
            rotated_y,
            rotated_z,
        ) = self.rotate_point(centred_point)

        denominator = (
            1.0
            + self.perspective * rotated_z
        )

        denominator = max(
            0.20,
            denominator,
        )

        perspective_scale = (
            self.zoom / denominator
        )

        screen_x = (
            canvas_width / 2.0
            + rotated_x * perspective_scale
        )

        screen_y = (
            canvas_height / 2.0
            - rotated_y * perspective_scale
        )

        return ProjectedPoint(
            screen_x=screen_x,
            screen_y=screen_y,
            depth=rotated_z,
        )


# ----------------------------------------------------------------------
# Main lattice model
# ----------------------------------------------------------------------

class Lattice3D:
    """
    The complete non-graphical model for a 3D Dots and Boxes board.
    """

    VALID_PLAYERS = {"human", "computer"}

    def __init__(
        self,
        x_cells: int = 2,
        y_cells: int = 2,
        z_cells: int = 2,
        scoring_rules: Optional[
            ScoringRules
        ] = None,
    ) -> None:
        """
        Build a lattice using configurable progressive cube scoring.
        """
        self._validate_dimensions(
            x_cells,
            y_cells,
            z_cells,
        )

        self.x_cells = x_cells
        self.y_cells = y_cells
        self.z_cells = z_cells

        self.scoring_rules = (
            scoring_rules
            if scoring_rules is not None
            else DEFAULT_SCORING_RULES
        )

        if not isinstance(
            self.scoring_rules,
            ScoringRules,
        ):
            raise TypeError(
                "scoring_rules must be a ScoringRules instance."
            )

        self.points: Dict[
            Point3D,
            LatticePoint,
        ] = {}

        self.edges: Dict[
            EdgeKey,
            Edge,
        ] = {}

        self.faces: Dict[
            FaceKey,
            Face,
        ] = {}

        self.cubes: Dict[
            CubeKey,
            Cube,
        ] = {}

        self.scores: Dict[
            str,
            int,
        ] = {
            "human": 0,
            "computer": 0,
        }

        # Compatibility dictionary retained from Stage 6.
        # It records the player who first achieved a positive value on
        # each cube.
        self._completed_cube_owners: Dict[
            CubeKey,
            str,
        ] = {}

        # The total score value already credited to each player for each
        # cube. This prevents a fifth or sixth face from re-awarding the
        # full cube value.
        self._cube_score_values: Dict[
            CubeKey,
            Dict[str, int],
        ] = {}

        self._build_points()
        self._build_edges()
        self._build_faces()
        self._build_cubes()
        self._link_faces_to_edges()
        self._link_cubes_to_faces()

        self._cube_score_values = {
            cube_key: {
                "human": 0,
                "computer": 0,
            }
            for cube_key in self.cubes
        }

        self.validate_structure()

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------

    @staticmethod
    def _validate_dimensions(
        x_cells: int,
        y_cells: int,
        z_cells: int,
    ) -> None:
        dimensions = (x_cells, y_cells, z_cells)

        if any(isinstance(value, bool) for value in dimensions):
            raise TypeError("Lattice dimensions must be integers, not booleans.")

        if not all(isinstance(value, int) for value in dimensions):
            raise TypeError("All lattice dimensions must be integers.")

        if any(value < 1 for value in dimensions):
            raise ValueError(
                "Each lattice dimension must contain at least one cell."
            )

    def _build_points(self) -> None:
        """
        Create every lattice intersection.
        """
        for x in range(self.x_cells + 1):
            for y in range(self.y_cells + 1):
                for z in range(self.z_cells + 1):
                    position = (x, y, z)
                    self.points[position] = LatticePoint(position)

    def _add_edge(
        self,
        point_a: Point3D,
        point_b: Point3D,
        axis: str,
    ) -> None:
        key = canonical_edge(point_a, point_b)

        if key in self.edges:
            raise ValueError(f"Duplicate edge generated: {key}")

        self.edges[key] = Edge(
            key=key,
            axis=axis,
        )

    def _build_edges(self) -> None:
        """
        Generate unit-length edges parallel to X, Y and Z.
        """

        # X-axis edges
        for x in range(self.x_cells):
            for y in range(self.y_cells + 1):
                for z in range(self.z_cells + 1):
                    self._add_edge(
                        (x, y, z),
                        (x + 1, y, z),
                        axis="X",
                    )

        # Y-axis edges
        for x in range(self.x_cells + 1):
            for y in range(self.y_cells):
                for z in range(self.z_cells + 1):
                    self._add_edge(
                        (x, y, z),
                        (x, y + 1, z),
                        axis="Y",
                    )

        # Z-axis edges
        for x in range(self.x_cells + 1):
            for y in range(self.y_cells + 1):
                for z in range(self.z_cells):
                    self._add_edge(
                        (x, y, z),
                        (x, y, z + 1),
                        axis="Z",
                    )

    def _add_face(
        self,
        ordered_points: Tuple[
            Point3D,
            Point3D,
            Point3D,
            Point3D,
        ],
        plane: str,
    ) -> None:
        """
        Add a square face from four points supplied in perimeter order.
        """
        p0, p1, p2, p3 = ordered_points

        edge_keys = (
            canonical_edge(p0, p1),
            canonical_edge(p1, p2),
            canonical_edge(p2, p3),
            canonical_edge(p3, p0),
        )

        key = canonical_face(ordered_points)

        if key in self.faces:
            raise ValueError(f"Duplicate face generated: {key}")

        self.faces[key] = Face(
            key=key,
            ordered_points=ordered_points,
            edge_keys=edge_keys,
            plane=plane,
        )

    def _build_faces(self) -> None:
        """
        Generate every unit square in all three principal planes.
        """

        # XY faces: z remains constant
        for x in range(self.x_cells):
            for y in range(self.y_cells):
                for z in range(self.z_cells + 1):
                    self._add_face(
                        (
                            (x, y, z),
                            (x + 1, y, z),
                            (x + 1, y + 1, z),
                            (x, y + 1, z),
                        ),
                        plane="XY",
                    )

        # XZ faces: y remains constant
        for x in range(self.x_cells):
            for y in range(self.y_cells + 1):
                for z in range(self.z_cells):
                    self._add_face(
                        (
                            (x, y, z),
                            (x + 1, y, z),
                            (x + 1, y, z + 1),
                            (x, y, z + 1),
                        ),
                        plane="XZ",
                    )

        # YZ faces: x remains constant
        for x in range(self.x_cells + 1):
            for y in range(self.y_cells):
                for z in range(self.z_cells):
                    self._add_face(
                        (
                            (x, y, z),
                            (x, y + 1, z),
                            (x, y + 1, z + 1),
                            (x, y, z + 1),
                        ),
                        plane="YZ",
                    )

    def _build_cubes(self) -> None:
        """
        Generate every unit cube and identify its six faces.
        """
        for x in range(self.x_cells):
            for y in range(self.y_cells):
                for z in range(self.z_cells):
                    p000 = (x, y, z)
                    p100 = (x + 1, y, z)
                    p010 = (x, y + 1, z)
                    p110 = (x + 1, y + 1, z)

                    p001 = (x, y, z + 1)
                    p101 = (x + 1, y, z + 1)
                    p011 = (x, y + 1, z + 1)
                    p111 = (x + 1, y + 1, z + 1)

                    face_keys = (
                        # Front and rear XY faces
                        canonical_face((p000, p100, p110, p010)),
                        canonical_face((p001, p101, p111, p011)),

                        # Bottom and top XZ faces
                        canonical_face((p000, p100, p101, p001)),
                        canonical_face((p010, p110, p111, p011)),

                        # Left and right YZ faces
                        canonical_face((p000, p010, p011, p001)),
                        canonical_face((p100, p110, p111, p101)),
                    )

                    cube_key = (x, y, z)

                    self.cubes[cube_key] = Cube(
                        key=cube_key,
                        corner_points=(
                            p000,
                            p100,
                            p010,
                            p110,
                            p001,
                            p101,
                            p011,
                            p111,
                        ),
                        face_keys=face_keys,
                    )

    def _link_faces_to_edges(self) -> None:
        """
        Record which faces touch each edge.
        """
        for face_key, face in self.faces.items():
            for edge_key in face.edge_keys:
                self.edges[edge_key].face_keys.add(face_key)

    def _link_cubes_to_faces(self) -> None:
        """
        Record which cubes touch each face.
        """
        for cube_key, cube in self.cubes.items():
            for face_key in cube.face_keys:
                self.faces[face_key].cube_keys.add(cube_key)

    # ------------------------------------------------------------------
    # Expected counts
    # ------------------------------------------------------------------

    @property
    def expected_point_count(self) -> int:
        return (
            (self.x_cells + 1)
            * (self.y_cells + 1)
            * (self.z_cells + 1)
        )

    @property
    def expected_edge_count(self) -> int:
        x_edges = (
            self.x_cells
            * (self.y_cells + 1)
            * (self.z_cells + 1)
        )

        y_edges = (
            (self.x_cells + 1)
            * self.y_cells
            * (self.z_cells + 1)
        )

        z_edges = (
            (self.x_cells + 1)
            * (self.y_cells + 1)
            * self.z_cells
        )

        return x_edges + y_edges + z_edges

    @property
    def expected_face_count(self) -> int:
        xy_faces = (
            self.x_cells
            * self.y_cells
            * (self.z_cells + 1)
        )

        xz_faces = (
            self.x_cells
            * (self.y_cells + 1)
            * self.z_cells
        )

        yz_faces = (
            (self.x_cells + 1)
            * self.y_cells
            * self.z_cells
        )

        return xy_faces + xz_faces + yz_faces

    @property
    def expected_cube_count(self) -> int:
        return self.x_cells * self.y_cells * self.z_cells

    # ------------------------------------------------------------------
    # Game-state methods
    # ------------------------------------------------------------------

    def face_key_from_opposite_vertices(
        self,
        point_a: Point3D,
        point_b: Point3D,
    ) -> FaceKey:
        """
        Resolve two selected opposite vertices to a face on this board.
        """
        if (
            point_a not in self.points
            or point_b not in self.points
        ):
            raise ValueError(
                "Both selected vertices must belong to this lattice."
            )
    
        face_key = opposite_vertices_to_face_key(
            point_a,
            point_b,
        )
    
        if face_key not in self.faces:
            raise ValueError(
                "The selected vertices do not define a face "
                "on this lattice."
            )
    
        return face_key
    
    
    def opposite_vertices_for_face(
        self,
        face_key: FaceKey,
    ) -> Tuple[Point3D, Point3D]:
        """
        Return one valid opposite-corner pair for an existing face.
    
        The face's perimeter order is p0, p1, p2, p3, so p0 and p2
        are opposite corners.
        """
        face = self.faces[face_key]
    
        return (
            face.ordered_points[0],
            face.ordered_points[2],
        )
    
    
    def available_faces(
        self,
    ) -> List[FaceKey]:
        """
        Return every face that has not yet been claimed.
        """
        return [
            face_key
            for face_key, face
            in self.faces.items()
            if not face.is_claimed
        ]
    
    
    def claimed_faces(
        self,
    ) -> List[FaceKey]:
        """
        Return every face that has already been claimed.
        """
        return [
            face_key
            for face_key, face
            in self.faces.items()
            if face.is_claimed
        ]
    
    def cube_face_counts(
        self,
        cube_key: CubeKey,
    ) -> Dict[str, int]:
        """
        Return the number of faces of the cube owned by each player.

        Unclaimed faces are not included in either player's count.
        """
        if cube_key not in self.cubes:
            raise KeyError(
                f"Unknown cube key: {cube_key}"
            )

        cube = self.cubes[cube_key]

        return {
            "human": sum(
                self.faces[face_key].owner
                == "human"
                for face_key in cube.face_keys
            ),
            "computer": sum(
                self.faces[face_key].owner
                == "computer"
                for face_key in cube.face_keys
            ),
        }


    def cube_unclaimed_face_count(
        self,
        cube_key: CubeKey,
    ) -> int:
        """
        Return the number of unclaimed faces surrounding one cube.
        """
        counts = self.cube_face_counts(
            cube_key
        )

        return (
            6
            - counts["human"]
            - counts["computer"]
        )

    def cube_score_value(
        self,
        cube_key: CubeKey,
        player: str,
    ) -> int:
        """
        Return the total score value currently earned by one player from
        one cube according to the active scoring table.
        """
        if player not in self.VALID_PLAYERS:
            raise ValueError(
                f"Unknown player {player!r}."
            )

        counts = self.cube_face_counts(
            cube_key
        )

        return (
            self.scoring_rules
            .value_for_faces(
                counts[player]
            )
        )

    def cube_display_status(
        self,
        cube_key: CubeKey,
        preview_face_key: Optional[
            FaceKey
        ] = None,
        preview_player: Optional[
            str
        ] = None,
    ) -> CubeDisplayStatus:
        """
        Return complete display information for one cube.

        If preview_face_key is an unclaimed face touching this cube,
        preview_points shows the score increase preview_player would
        receive from that cube alone.
        """
        if cube_key not in self.cubes:
            raise KeyError(
                f"Unknown cube key: {cube_key}"
            )

        if (
            preview_player is not None
            and preview_player
            not in self.VALID_PLAYERS
        ):
            raise ValueError(
                f"Unknown preview player "
                f"{preview_player!r}."
            )

        counts = self.cube_face_counts(
            cube_key
        )

        human_faces = counts[
            "human"
        ]

        computer_faces = counts[
            "computer"
        ]

        unclaimed_faces = (
            6
            - human_faces
            - computer_faces
        )

        human_value = (
            self.scoring_rules
            .value_for_faces(
                human_faces
            )
        )

        computer_value = (
            self.scoring_rules
            .value_for_faces(
                computer_faces
            )
        )

        preview_points = 0

        if (
            preview_face_key is not None
            and preview_player is not None
            and preview_face_key
            in self.faces
        ):
            preview_face = self.faces[
                preview_face_key
            ]

            if (
                cube_key
                in preview_face.cube_keys
                and not preview_face.is_claimed
            ):
                old_count = counts[
                    preview_player
                ]

                preview_points = (
                    self.scoring_rules
                    .increment(
                        old_count,
                        old_count + 1,
                    )
                )

        return CubeDisplayStatus(
            cube_key=cube_key,
            human_faces=human_faces,
            computer_faces=computer_faces,
            unclaimed_faces=(
                unclaimed_faces
            ),
            human_value=human_value,
            computer_value=computer_value,
            owner=self.cube_owner(
                cube_key
            ),
            is_contested=(
                self.is_cube_contested(
                    cube_key
                )
            ),
            is_tied=self.is_cube_tied(
                cube_key
            ),
            preview_player=(
                preview_player
            ),
            preview_points=(
                preview_points
            ),
        )


    def cube_centre(
        self,
        cube_key: CubeKey,
    ) -> Tuple[
        float,
        float,
        float,
    ]:
        """
        Return the 3D centre of a unit cube.

        Cube keys identify the cube's minimum X, Y and Z corner.
        """
        if cube_key not in self.cubes:
            raise KeyError(
                f"Unknown cube key: {cube_key}"
            )

        x, y, z = cube_key

        return (
            x + 0.5,
            y + 0.5,
            z + 0.5,
        )







    def credited_cube_value(
        self,
        cube_key: CubeKey,
        player: str,
    ) -> int:
        """
        Return the value already added to the player's total score for
        this cube.
        """
        if cube_key not in self.cubes:
            raise KeyError(
                f"Unknown cube key: {cube_key}"
            )

        if player not in self.VALID_PLAYERS:
            raise ValueError(
                f"Unknown player {player!r}."
            )

        return self._cube_score_values[
            cube_key
        ][player]

    def cube_score_increment_for_face(
        self,
        cube_key: CubeKey,
        player: str,
    ) -> int:
        """
        Return the points the player would gain from claiming one more
        face of this cube.

        This does not change the board.
        """
        if player not in self.VALID_PLAYERS:
            raise ValueError(
                f"Unknown player {player!r}."
            )

        counts = self.cube_face_counts(
            cube_key
        )

        current_faces = counts[
            player
        ]

        if current_faces >= 6:
            return 0

        current_value = (
            self.scoring_rules
            .value_for_faces(
                current_faces
            )
        )

        next_value = (
            self.scoring_rules
            .value_for_faces(
                current_faces + 1
            )
        )

        return max(
            0,
            next_value - current_value,
        )

    def face_score_increment(
        self,
        face_key: FaceKey,
        player: str,
    ) -> int:
        """
        Return the total immediate points the player would gain by
        claiming this face.

        An internal face may increase the value of two adjacent cubes.
        """
        if face_key not in self.faces:
            raise KeyError(
                f"Unknown face key: {face_key}"
            )

        if player not in self.VALID_PLAYERS:
            raise ValueError(
                f"Unknown player {player!r}."
            )

        face = self.faces[
            face_key
        ]

        if face.is_claimed:
            return 0

        return sum(
            self.cube_score_increment_for_face(
                cube_key,
                player,
            )
            for cube_key in face.cube_keys
        )

    def move_earns_extra_turn(
        self,
        result: MoveResult,
    ) -> bool:
        """
        Apply the active configurable extra-turn rule.
        """
        return (
            self.scoring_rules
            .extra_turn_for_score
            and result.points_added > 0
        )




    
    def cube_owner(
        self,
        cube_key: CubeKey,
    ) -> Optional[str]:
        """
        Return the player who first secured a positive value from the
        cube.

        Under the default table this occurs when a player claims their
        fourth face. Ownership remains fixed, but that player may later
        increase the cube's value by claiming a fifth or sixth face.
        """
        if cube_key not in self.cubes:
            raise KeyError(
                f"Unknown cube key: {cube_key}"
            )

        recorded_owner = (
            self._completed_cube_owners.get(
                cube_key
            )
        )

        if recorded_owner is not None:
            return recorded_owner

        counts = self.cube_face_counts(
            cube_key
        )

        human_value = (
            self.scoring_rules
            .value_for_faces(
                counts["human"]
            )
        )

        computer_value = (
            self.scoring_rules
            .value_for_faces(
                counts["computer"]
            )
        )

        if human_value > 0:
            return "human"

        if computer_value > 0:
            return "computer"

        return None
    
    
    def is_cube_complete(
        self,
        cube_key: CubeKey,
    ) -> bool:
        """
        Compatibility function.

        Return True once either player has earned a positive score from
        the cube.
        """
        return (
            self.cube_owner(
                cube_key
            )
            is not None
        )

    def is_cube_tied(
        self,
        cube_key: CubeKey,
    ) -> bool:
        """
        Return True when all six faces have been claimed and ownership
        is divided equally, three faces each.

        A tied cube scores for neither player.
        """
        if cube_key not in self.cubes:
            raise KeyError(
                f"Unknown cube key: {cube_key}"
            )

        # A recorded owner always takes precedence.
        if (
            cube_key
            in self._completed_cube_owners
        ):
            return False

        counts = self.cube_face_counts(
            cube_key
        )

        claimed_count = (
            counts["human"]
            + counts["computer"]
        )

        return (
            claimed_count == 6
            and counts["human"] == 3
            and counts["computer"] == 3
        )
    
 
    
    def is_cube_contested(
        self,
        cube_key: CubeKey,
    ) -> bool:
        """
        Return True when both players own at least one face, but neither
        player has yet secured the cube.

        A tied 3-3 cube is no longer actively contested because every
        face has already been claimed.
        """
        if cube_key not in self.cubes:
            raise KeyError(
                f"Unknown cube key: {cube_key}"
            )

        if (
            self.cube_owner(cube_key)
            is not None
        ):
            return False

        if self.is_cube_tied(cube_key):
            return False

        counts = self.cube_face_counts(
            cube_key
        )

        return (
            counts["human"] > 0
            and counts["computer"] > 0
        )    
    
    
    def is_cube_blocked(
        self,
        cube_key: CubeKey,
    ) -> bool:
        """
        Compatibility method retained until the Stage 6B interface
        update.

        Under majority scoring, mixed ownership does not automatically
        block a cube. Only a completed 3-3 split is treated as tied.

        Stage 6B will replace the 'Blocked cubes' display with separate
        'Contested cubes' and 'Tied cubes' values.
        """
        return self.is_cube_tied(
            cube_key
        )
    
    
    def claim_face(
        self,
        point_a: Point3D,
        point_b: Point3D,
        player: str,
    ) -> MoveResult:
        """
        Claim a face and award only the incremental score increase.

        Example using the default scoring table:

            third to fourth face: 0 -> 1, award 1
            fourth to fifth face: 1 -> 2, award 1
            fifth to sixth face:  2 -> 3, award 1

        A shared internal face may increase two adjacent cubes.
        """
        if player not in self.VALID_PLAYERS:
            raise ValueError(
                f"Unknown player {player!r}. "
                f"Expected one of "
                f"{sorted(self.VALID_PLAYERS)}."
            )

        face_key = (
            self.face_key_from_opposite_vertices(
                point_a,
                point_b,
            )
        )

        face = self.faces[
            face_key
        ]

        if face.is_claimed:
            raise ValueError(
                f"Face {face_key} has already "
                f"been claimed by {face.owner}."
            )

        affected_cubes = sorted(
            face.cube_keys
        )

        # Store counts before the face changes ownership.
        old_face_counts = {
            cube_key: (
                self.cube_face_counts(
                    cube_key
                )[player]
            )
            for cube_key in affected_cubes
        }

        face.owner = player

        increased_cubes: List[
            CubeKey
        ] = []

        cube_point_increases: Dict[
            CubeKey,
            int,
        ] = {}

        total_points_added = 0

        for cube_key in affected_cubes:
            old_count = (
                old_face_counts[
                    cube_key
                ]
            )

            new_count = (
                self.cube_face_counts(
                    cube_key
                )[player]
            )

            old_value = (
                self.scoring_rules
                .value_for_faces(
                    old_count
                )
            )

            new_value = (
                self.scoring_rules
                .value_for_faces(
                    new_count
                )
            )

            # Use both the rule-derived old value and the stored credited
            # value defensively. Normally these are identical.
            credited_value = (
                self._cube_score_values[
                    cube_key
                ][player]
            )

            score_increase = max(
                0,
                new_value
                - max(
                    old_value,
                    credited_value,
                ),
            )

            self._cube_score_values[
                cube_key
            ][player] = max(
                credited_value,
                new_value,
            )

            if score_increase <= 0:
                continue

            self.scores[
                player
            ] += score_increase

            total_points_added += (
                score_increase
            )

            increased_cubes.append(
                cube_key
            )

            cube_point_increases[
                cube_key
            ] = score_increase

            # Record ownership when the cube first reaches a positive
            # scoring tier. Later increments do not change ownership.
            if (
                cube_key
                not in self._completed_cube_owners
            ):
                self._completed_cube_owners[
                    cube_key
                ] = player

        return MoveResult(
            player=player,
            face_key=face_key,
            affected_cubes=affected_cubes,
            increased_cubes=increased_cubes,
            points_added=total_points_added,
            cube_point_increases=(
                cube_point_increases
            ),
        )
    
    
    def reset_game(
        self,
    ) -> None:
        """
        Clear ownership, scores and credited progressive cube values.
        """
        for edge in self.edges.values():
            edge.owner = None

        for face in self.faces.values():
            face.owner = None

        self.scores = {
            "human": 0,
            "computer": 0,
        }

        self._completed_cube_owners.clear()

        self._cube_score_values = {
            cube_key: {
                "human": 0,
                "computer": 0,
            }
            for cube_key in self.cubes
        }
    
    
    @property
    def game_is_over(
        self,
    ) -> bool:
        """
        End the initial implementation when every face is claimed.
        """
        return all(
            face.is_claimed
            for face in self.faces.values()
        )

    # ------------------------------------------------------------------
    # Structural validation
    # ------------------------------------------------------------------

    def validate_structure(self) -> None:
        """
        Run internal consistency checks.

        Raises AssertionError if any generated data is inconsistent.
        """

        # Correct total numbers
        assert len(self.points) == self.expected_point_count
        assert len(self.edges) == self.expected_edge_count
        assert len(self.faces) == self.expected_face_count
        assert len(self.cubes) == self.expected_cube_count

        # Every edge links two existing adjacent points.
        for edge_key, edge in self.edges.items():
            point_a, point_b = edge_key

            assert point_a in self.points
            assert point_b in self.points
            assert points_are_adjacent(point_a, point_b)
            assert edge.axis in {"X", "Y", "Z"}

        # Every face has four existing points and four existing edges.
        for face_key, face in self.faces.items():
            assert len(face_key) == 4
            assert len(set(face_key)) == 4
            assert face.plane in {"XY", "XZ", "YZ"}
            assert len(face.edge_keys) == 4
            assert len(set(face.edge_keys)) == 4

            for point in face.key:
                assert point in self.points

            for edge_key in face.edge_keys:
                assert edge_key in self.edges
                assert face_key in self.edges[edge_key].face_keys

        # Every cube has 8 corners and 6 faces.
        for cube_key, cube in self.cubes.items():
            assert len(cube.corner_points) == 8
            assert len(set(cube.corner_points)) == 8
            assert len(cube.face_keys) == 6
            assert len(set(cube.face_keys)) == 6

            for point in cube.corner_points:
                assert point in self.points

            for face_key in cube.face_keys:
                assert face_key in self.faces
                assert cube_key in self.faces[face_key].cube_keys

    # ------------------------------------------------------------------
    # Reporting
    # ------------------------------------------------------------------

    def summary(
        self,
    ) -> str:
        """
        Return a readable progressive-scoring board summary.
        """
        edge_axis_counts = {
            axis: sum(
                edge.axis == axis
                for edge in self.edges.values()
            )
            for axis in (
                "X",
                "Y",
                "Z",
            )
        }

        face_plane_counts = {
            plane: sum(
                face.plane == plane
                for face in self.faces.values()
            )
            for plane in (
                "XY",
                "XZ",
                "YZ",
            )
        }

        secured_cubes = len(
            self._completed_cube_owners
        )

        contested_cubes = sum(
            self.is_cube_contested(
                cube_key
            )
            for cube_key in self.cubes
        )

        tied_cubes = sum(
            self.is_cube_tied(
                cube_key
            )
            for cube_key in self.cubes
        )

        scoring_table = ", ".join(
            f"{face_count}:{value}"
            for face_count, value
            in enumerate(
                self.scoring_rules
                .cube_values
            )
        )

        return (
            f"3D lattice: "
            f"{self.x_cells} x "
            f"{self.y_cells} x "
            f"{self.z_cells} cells\n"
            f"Points: {len(self.points)}\n"
            f"Edges: {len(self.edges)} "
            f"(X={edge_axis_counts['X']}, "
            f"Y={edge_axis_counts['Y']}, "
            f"Z={edge_axis_counts['Z']})\n"
            f"Faces: {len(self.faces)} "
            f"(XY={face_plane_counts['XY']}, "
            f"XZ={face_plane_counts['XZ']}, "
            f"YZ={face_plane_counts['YZ']})\n"
            f"Cubes: {len(self.cubes)}\n"
            f"Available face moves: "
            f"{len(self.available_faces())}\n"
            f"Secured cubes: "
            f"{secured_cubes}\n"
            f"Contested cubes: "
            f"{contested_cubes}\n"
            f"Tied cubes: "
            f"{tied_cubes}\n"
            f"Scoring table: "
            f"{scoring_table}\n"
            f"Scores: {self.scores}"
        )


# ----------------------------------------------------------------------
# Stage 2: Tkinter wireframe renderer
# ----------------------------------------------------------------------

class Stage4DotsAndBoxes3DApp:
    """
    Stage 2 graphical display.

    This class draws the lattice as a fixed 3D wireframe. It does not
    yet allow rotation or edge selection.
    """

    BACKGROUND_COLOUR = "#101622"
    PANEL_COLOUR = "#182131"

    EDGE_COLOUR = "#8FA7C2"
    EDGE_OUTLINE_COLOUR = "#111827"
    POINT_COLOUR = "#EAF2FA"
    POINT_OUTLINE_COLOUR = "#233044"

    AXIS_X_COLOUR = "#EF6B73"
    AXIS_Y_COLOUR = "#70D58C"
    AXIS_Z_COLOUR = "#65A7FF"

    TITLE_COLOUR = "#FFFFFF"
    TEXT_COLOUR = "#C6D3E1"
    MUTED_TEXT_COLOUR = "#8FA1B5"

    MIN_CANVAS_WIDTH = 500
    MIN_CANVAS_HEIGHT = 450

    HOVER_COLOUR = "#FFD84D"
    HOVER_GLOW_COLOUR = "#5A4815"

    EDGE_PICK_DISTANCE = 12.0
    EDGE_DISTANCE_TOLERANCE = 2.5

    NORMAL_EDGE_WIDTH = 3
    HOVER_EDGE_WIDTH = 6

    CLAIMED_EDGE_WIDTH = 5

    HUMAN_EDGE_COLOUR = "#35C2FF"
    COMPUTER_EDGE_COLOUR = "#FF7085"

    PENDING_EDGE_COLOUR = "#FFB020"
    PENDING_GLOW_COLOUR = "#5C3C08"

    HUMAN_FACE_COLOUR = "#174D66"
    COMPUTER_FACE_COLOUR = "#662A36"

    CLICK_DRAG_THRESHOLD = 5
    COMPUTER_DELAY_MS = 450

    # Stage 8B cube-status badges.
    CUBE_BADGE_BACKGROUND = "#111A27"
    CUBE_BADGE_TEXT = "#F2F6FA"
    CUBE_BADGE_MUTED_TEXT = "#A5B4C4"

    CUBE_BADGE_OPEN_BORDER = "#52677D"
    CUBE_BADGE_CONTESTED_BORDER = "#FFB020"
    CUBE_BADGE_TIED_BORDER = "#AAB4BF"

    CUBE_BADGE_HUMAN_BORDER = "#35C2FF"
    CUBE_BADGE_COMPUTER_BORDER = "#FF7085"

    CUBE_BADGE_PREVIEW_BORDER = "#75E6A4"
    CUBE_BADGE_PREVIEW_TEXT = "#A9FFC9"

    CUBE_BADGE_HALF_WIDTH = 39
    CUBE_BADGE_HALF_HEIGHT = 20

    CUBE_BADGE_FONT = (
        "Consolas",
        8,
        "bold",
    )

    CUBE_BADGE_VALUE_FONT = (
        "Consolas",
        7,
    )




    def __init__(
        self,
        root: tk.Tk,
        board: Lattice3D,
    ) -> None:
        self.root = root
        self.board = board
        self.camera = Camera3D()

        self.projected_points: Dict[
            Point3D,
            ProjectedPoint,
        ] = {}

        self.redraw_after_id: Optional[
            str
        ] = None

        self.computer_after_id: Optional[
            str
        ] = None

        # ----------------------------------------------------------
        # Camera-drag state
        # ----------------------------------------------------------

        self.drag_mode: Optional[str] = None

        self.last_mouse_position: Optional[
            Tuple[int, int]
        ] = None

        self.left_press_position: Optional[
            Tuple[int, int]
        ] = None

        self.view_description = "Free view"

        # ----------------------------------------------------------
        # Edge-highlighting state
        # ----------------------------------------------------------

        self.hovered_edge_key: Optional[
            EdgeKey
        ] = None

        self.hover_candidates: List[
            EdgeCandidate
        ] = []

        self.hover_candidate_index = 0

        self.mouse_position: Optional[
            Tuple[int, int]
        ] = None

        # ----------------------------------------------------------
        # Stage 5 game state
        # ----------------------------------------------------------

        self.current_player: Optional[
            str
        ] = "human"

        self.pending_edge_key: Optional[
            EdgeKey
        ] = None

        self.last_move_result: Optional[
            MoveResult
        ] = None

        self.game_ended = False

        self.turn_message = (
            "Your turn. Click an unclaimed "
            "edge to preview it."
        )


        # Stage 8B cube-centre badges.
        self.show_cube_badges = True


        self._configure_window()
        self._build_interface()
        self._bind_events()

        self.root.after(
            20,
            self.redraw,
        )

    # ------------------------------------------------------------------
    # Creating the window
    # ------------------------------------------------------------------

    def _configure_window(self) -> None:
        """
        Configure the Stage 5 application window.
        """
        self.root.title(
            "3D Dots and Boxes - Stage 5"
        )

        self.root.geometry("1140x860")
        self.root.minsize(900, 700)

        self.root.configure(
            bg=self.BACKGROUND_COLOUR
        )

    def _build_interface(self) -> None:
        """
        Create the complete Stage 5 window layout.
        """
        self.main_frame = tk.Frame(
            self.root,
            bg=self.BACKGROUND_COLOUR,
        )
        self.main_frame.pack(
            fill=tk.BOTH,
            expand=True,
        )

        # ----------------------------------------------------------
        # Header
        # ----------------------------------------------------------

        self.header_frame = tk.Frame(
            self.main_frame,
            bg=self.PANEL_COLOUR,
            height=72,
        )
        self.header_frame.pack(
            fill=tk.X,
        )
        self.header_frame.pack_propagate(
            False
        )

        tk.Label(
            self.header_frame,
            text="3D DOTS AND BOXES",
            font=("Segoe UI", 18, "bold"),
            fg=self.TITLE_COLOUR,
            bg=self.PANEL_COLOUR,
        ).pack(
            side=tk.LEFT,
            padx=(22, 10),
            pady=16,
        )

        tk.Label(
            self.header_frame,
            text=(
                "STAGE 5  •  "
                "MOVE SELECTION AND TURNS"
            ),
            font=("Segoe UI", 10, "bold"),
            fg=self.PENDING_EDGE_COLOUR,
            bg=self.PANEL_COLOUR,
        ).pack(
            side=tk.LEFT,
            padx=8,
            pady=20,
        )

        # ----------------------------------------------------------
        # Canvas and side panel
        # ----------------------------------------------------------

        self.content_frame = tk.Frame(
            self.main_frame,
            bg=self.BACKGROUND_COLOUR,
        )
        self.content_frame.pack(
            fill=tk.BOTH,
            expand=True,
        )

        self.canvas = tk.Canvas(
            self.content_frame,
            bg=self.BACKGROUND_COLOUR,
            highlightthickness=0,
            bd=0,
            cursor="crosshair",
            takefocus=True,
        )
        self.canvas.pack(
            side=tk.LEFT,
            fill=tk.BOTH,
            expand=True,
        )

        self.side_panel = tk.Frame(
            self.content_frame,
            bg=self.PANEL_COLOUR,
            width=300,
        )
        self.side_panel.pack(
            side=tk.RIGHT,
            fill=tk.Y,
        )
        self.side_panel.pack_propagate(
            False
        )

        self._build_side_panel()

    def _build_side_panel(self) -> None:
        """
        Build the complete Stage 5 game and camera panel.
        """

        # ----------------------------------------------------------
        # Game and scores
        # ----------------------------------------------------------

        tk.Label(
            self.side_panel,
            text="GAME",
            font=("Segoe UI", 11, "bold"),
            fg=self.PENDING_EDGE_COLOUR,
            bg=self.PANEL_COLOUR,
        ).pack(
            anchor="w",
            padx=20,
            pady=(14, 4),
        )

        self.turn_value_label = tk.Label(
            self.side_panel,
            text="",
            justify=tk.LEFT,
            anchor="w",
            font=("Segoe UI", 10, "bold"),
            fg=self.TEXT_COLOUR,
            bg=self.PANEL_COLOUR,
        )
        self.turn_value_label.pack(
            anchor="w",
            fill=tk.X,
            padx=20,
        )

        self.score_value_label = tk.Label(
            self.side_panel,
            text="",
            justify=tk.LEFT,
            anchor="w",
            font=("Consolas", 9),
            fg=self.TEXT_COLOUR,
            bg=self.PANEL_COLOUR,
        )
        self.score_value_label.pack(
            anchor="w",
            fill=tk.X,
            padx=20,
            pady=(4, 0),
        )

        self.selection_value_label = tk.Label(
            self.side_panel,
            text="",
            justify=tk.LEFT,
            anchor="w",
            wraplength=255,
            font=("Consolas", 8),
            fg=self.MUTED_TEXT_COLOUR,
            bg=self.PANEL_COLOUR,
        )
        self.selection_value_label.pack(
            anchor="w",
            fill=tk.X,
            padx=20,
            pady=(6, 0),
        )

        move_button_row = tk.Frame(
            self.side_panel,
            bg=self.PANEL_COLOUR,
        )
        move_button_row.pack(
            fill=tk.X,
            padx=16,
            pady=(8, 0),
        )

        self.confirm_button = tk.Button(
            move_button_row,
            text="Confirm",
            command=self.confirm_pending_move,
            font=("Segoe UI", 9, "bold"),
            fg="#FFFFFF",
            bg="#2E7D32",
            activebackground="#3D9A43",
            activeforeground="#FFFFFF",
            disabledforeground="#77818D",
            relief=tk.FLAT,
            bd=0,
            width=10,
            cursor="hand2",
        )
        self.confirm_button.pack(
            side=tk.LEFT,
            padx=3,
        )

        self.cancel_button = tk.Button(
            move_button_row,
            text="Cancel",
            command=self.cancel_pending_move,
            font=("Segoe UI", 9, "bold"),
            fg=self.TEXT_COLOUR,
            bg="#2B394C",
            activebackground="#36485F",
            activeforeground="#FFFFFF",
            relief=tk.FLAT,
            bd=0,
            width=8,
            cursor="hand2",
        )
        self.cancel_button.pack(
            side=tk.LEFT,
            padx=3,
        )

        self._add_separator()

        # ----------------------------------------------------------
        # Camera
        # ----------------------------------------------------------

        tk.Label(
            self.side_panel,
            text="CAMERA",
            font=("Segoe UI", 11, "bold"),
            fg=self.AXIS_Z_COLOUR,
            bg=self.PANEL_COLOUR,
        ).pack(
            anchor="w",
            padx=20,
            pady=(9, 3),
        )

        self.camera_value_label = tk.Label(
            self.side_panel,
            text="",
            justify=tk.LEFT,
            font=("Consolas", 8),
            fg=self.TEXT_COLOUR,
            bg=self.PANEL_COLOUR,
        )
        self.camera_value_label.pack(
            anchor="w",
            padx=20,
        )

        axis_button_row = tk.Frame(
            self.side_panel,
            bg=self.PANEL_COLOUR,
        )
        axis_button_row.pack(
            fill=tk.X,
            padx=16,
            pady=(5, 0),
        )

        for axis, colour in (
            ("X", self.AXIS_X_COLOUR),
            ("Y", self.AXIS_Y_COLOUR),
            ("Z", self.AXIS_Z_COLOUR),
        ):
            tk.Button(
                axis_button_row,
                text=axis,
                command=(
                    lambda selected_axis=axis:
                    self.snap_to_axis(
                        selected_axis
                    )
                ),
                font=("Segoe UI", 9, "bold"),
                fg="#FFFFFF",
                bg=colour,
                activebackground=colour,
                activeforeground="#FFFFFF",
                relief=tk.FLAT,
                bd=0,
                width=3,
                cursor="hand2",
            ).pack(
                side=tk.LEFT,
                padx=3,
            )

        tk.Button(
            axis_button_row,
            text="Reset",
            command=self.reset_camera,
            font=("Segoe UI", 9, "bold"),
            fg=self.TEXT_COLOUR,
            bg="#2B394C",
            activebackground="#36485F",
            activeforeground="#FFFFFF",
            relief=tk.FLAT,
            bd=0,
            width=6,
            cursor="hand2",
        ).pack(
            side=tk.LEFT,
            padx=3,
        )

        self._add_separator()

        # ----------------------------------------------------------
        # Edge legend
        # ----------------------------------------------------------

        tk.Label(
            self.side_panel,
            text="EDGE LEGEND",
            font=("Segoe UI", 11, "bold"),
            fg=self.AXIS_Z_COLOUR,
            bg=self.PANEL_COLOUR,
        ).pack(
            anchor="w",
            padx=20,
            pady=(9, 2),
        )

        self._add_legend_item(
            "Human claimed",
            self.HUMAN_EDGE_COLOUR,
        )

        self._add_legend_item(
            "Computer claimed",
            self.COMPUTER_EDGE_COLOUR,
        )

        self._add_legend_item(
            "Pending move",
            self.PENDING_EDGE_COLOUR,
        )

        self._add_legend_item(
            "Pointer highlight",
            self.HOVER_COLOUR,
        )

        self._add_separator()

        # ----------------------------------------------------------
        # Controls
        # ----------------------------------------------------------

        tk.Label(
            self.side_panel,
            text="CONTROLS",
            font=("Segoe UI", 11, "bold"),
            fg=self.AXIS_Z_COLOUR,
            bg=self.PANEL_COLOUR,
        ).pack(
            anchor="w",
            padx=20,
            pady=(9, 3),
        )

        tk.Label(
            self.side_panel,
            text=(
                "Click           preview edge\n"
                "Enter           confirm move\n"
                "Backspace       cancel preview\n"
                "Tab             cycle overlaps\n"
                "Left-drag       rotate X / Y\n"
                "Right-drag      rotate Z\n"
                "Mouse wheel     zoom\n"
                "Esc             end game"
            ),
            justify=tk.LEFT,
            font=("Consolas", 8),
            fg=self.MUTED_TEXT_COLOUR,
            bg=self.PANEL_COLOUR,
        ).pack(
            anchor="w",
            padx=20,
        )

        game_button_row = tk.Frame(
            self.side_panel,
            bg=self.PANEL_COLOUR,
        )
        game_button_row.pack(
            fill=tk.X,
            padx=16,
            pady=(10, 0),
        )

        tk.Button(
            game_button_row,
            text="New game",
            command=self.new_game,
            font=("Segoe UI", 9, "bold"),
            fg="#FFFFFF",
            bg="#2E6FB7",
            activebackground="#3A83D1",
            activeforeground="#FFFFFF",
            relief=tk.FLAT,
            bd=0,
            width=10,
            cursor="hand2",
        ).pack(
            side=tk.LEFT,
            padx=3,
        )

        tk.Button(
            game_button_row,
            text="End game",
            command=self.end_game,
            font=("Segoe UI", 9, "bold"),
            fg="#FFFFFF",
            bg="#8E3D4B",
            activebackground="#A94A5A",
            activeforeground="#FFFFFF",
            relief=tk.FLAT,
            bd=0,
            width=10,
            cursor="hand2",
        ).pack(
            side=tk.LEFT,
            padx=3,
        )

        # ----------------------------------------------------------
        # Status
        # ----------------------------------------------------------

        self.status_label = tk.Label(
            self.side_panel,
            text="",
            justify=tk.LEFT,
            anchor="w",
            wraplength=255,
            font=("Segoe UI", 9, "bold"),
            fg=self.AXIS_Y_COLOUR,
            bg=self.PANEL_COLOUR,
        )
        self.status_label.pack(
            side=tk.BOTTOM,
            anchor="w",
            fill=tk.X,
            padx=20,
            pady=14,
        )

        self._update_camera_panel()
        self._update_game_panel()

    def _add_separator(self) -> None:
        tk.Frame(
            self.side_panel,
            bg="#2B394C",
            height=1,
        ).pack(
            fill=tk.X,
            padx=20,
            pady=(14, 0),
        )

    def _add_legend_item(
        self,
        text: str,
        colour: str,
    ) -> None:
        row = tk.Frame(
            self.side_panel,
            bg=self.PANEL_COLOUR,
        )
        row.pack(
            fill=tk.X,
            padx=20,
            pady=2,
        )

        sample = tk.Canvas(
            row,
            width=32,
            height=14,
            bg=self.PANEL_COLOUR,
            highlightthickness=0,
        )
        sample.pack(
            side=tk.LEFT,
        )

        sample.create_line(
            2,
            7,
            28,
            7,
            fill=colour,
            width=4,
        )

        tk.Label(
            row,
            text=text,
            font=("Segoe UI", 9),
            fg=self.TEXT_COLOUR,
            bg=self.PANEL_COLOUR,
        ).pack(
            side=tk.LEFT,
            padx=(8, 0),
        )

    def _update_camera_panel(self) -> None:
        self.camera_value_label.config(
            text=(
                f"X rotation  "
                f"{self.camera.rotation_x:7.1f}°\n"
                f"Y rotation  "
                f"{self.camera.rotation_y:7.1f}°\n"
                f"Z rotation  "
                f"{self.camera.rotation_z:7.1f}°\n"
                f"Zoom        "
                f"{self.camera.zoom:7.1f}"
            )
        )


    def _update_game_panel(
        self,
    ) -> None:
        """
        Update the Stage 8B score, selection and badge information.
        """
        if self.game_ended:
            turn_text = "GAME ENDED"
            turn_colour = (
                self.PREVIEW_FACE_COLOUR
            )

        elif (
            self.current_player
            == "human"
        ):
            turn_text = "YOUR TURN"
            turn_colour = (
                self.HUMAN_FACE_COLOUR
            )

        else:
            turn_text = (
                "COMPUTER TURN"
            )

            turn_colour = (
                self.COMPUTER_FACE_COLOUR
            )

        self.turn_value_label.config(
            text=turn_text,
            fg=turn_colour,
        )

        contested_cubes = sum(
            self.board.is_cube_contested(
                cube_key
            )
            for cube_key
            in self.board.cubes
        )

        tied_cubes = sum(
            self.board.is_cube_tied(
                cube_key
            )
            for cube_key
            in self.board.cubes
        )

        badge_text = (
            "shown"
            if self.show_cube_badges
            else "hidden"
        )

        scoring_values = (
            self.board
            .scoring_rules
            .cube_values
        )

        self.score_value_label.config(
            text=(
                f"Human score:      "
                f"{self.board.scores['human']:2d}\n"
                f"Computer score:   "
                f"{self.board.scores['computer']:2d}\n"
                f"Contested cubes:  "
                f"{contested_cubes:2d}\n"
                f"Tied cubes:       "
                f"{tied_cubes:2d}\n"
                f"Faces remaining:  "
                f"{len(self.board.available_faces()):3d}\n"
                f"Cube labels:      "
                f"{badge_text}\n\n"
                f"4 faces = "
                f"{scoring_values[4]} pt\n"
                f"5 faces = "
                f"{scoring_values[5]} pts\n"
                f"6 faces = "
                f"{scoring_values[6]} pts"
            )
        )

        preview_face_key = (
            self._current_preview_face()
        )

        if preview_face_key is not None:
            face = self.board.faces[
                preview_face_key
            ]

            immediate_points = (
                self.board
                .face_score_increment(
                    preview_face_key,
                    "human",
                )
            )

            affected_lines = []

            for cube_key in sorted(
                face.cube_keys
            ):
                status = (
                    self.board
                    .cube_display_status(
                        cube_key=(
                            cube_key
                        ),
                        preview_face_key=(
                            preview_face_key
                        ),
                        preview_player=(
                            "human"
                        ),
                    )
                )

                affected_lines.append(
                    (
                        f"{cube_key}: "
                        f"H{status.human_faces} "
                        f"C{status.computer_faces} "
                        f"U{status.unclaimed_faces}"
                        f"  +{status.preview_points}"
                    )
                )

            selection_text = (
                "FACE PREVIEW\n"
                f"Plane: {face.plane}\n"
                f"Move value: "
                f"+{immediate_points}\n\n"
                "Affected cubes:\n"
                + "\n".join(
                    affected_lines
                )
                + "\n\nEnter confirms."
            )

            selection_colour = (
                self.PREVIEW_FACE_COLOUR
            )

        elif (
            self.first_vertex
            is not None
        ):
            selection_text = (
                "FIRST VERTEX SELECTED\n"
                f"{self.first_vertex}\n\n"
                "Green choices: "
                f"{len(self.valid_second_vertices)}\n"
                "Hover over a green vertex "
                "to preview cube effects."
            )

            selection_colour = (
                self.VALID_SECOND_FILL
            )

        elif (
            self.hovered_vertex
            is not None
        ):
            candidate_count = len(
                self.vertex_candidates
            )

            selection_text = (
                "SELECTABLE FIRST VERTEX\n"
                f"{self.hovered_vertex}\n"
                f"Candidate "
                f"{self.vertex_candidate_index + 1} "
                f"of {candidate_count}\n"
                "Click to select."
            )

            selection_colour = (
                self.FIRST_OPTION_OUTLINE
            )

        elif (
            not self.game_ended
            and self.current_player
            == "human"
        ):
            selection_text = (
                "CHOOSE FIRST VERTEX\n"
                f"{len(self._selectable_vertices())} "
                "cyan vertices selectable.\n\n"
                "Cube badges show:\n"
                "H = Human faces\n"
                "C = Computer faces\n"
                "U = Unclaimed faces"
            )

            selection_colour = (
                self.FIRST_OPTION_OUTLINE
            )

        else:
            selection_text = (
                "No vertex selectable."
            )

            selection_colour = (
                self.MUTED_TEXT_COLOUR
            )

        self.selection_value_label.config(
            text=selection_text,
            fg=selection_colour,
        )

        can_confirm = (
            not self.game_ended
            and self.current_player
            == "human"
            and self.pending_face_key
            is not None
        )

        can_cancel = (
            not self.game_ended
            and self.current_player
            == "human"
            and (
                self.first_vertex
                is not None
                or self.pending_face_key
                is not None
            )
        )

        self.confirm_button.config(
            state=(
                tk.NORMAL
                if can_confirm
                else tk.DISABLED
            )
        )

        self.cancel_button.config(
            state=(
                tk.NORMAL
                if can_cancel
                else tk.DISABLED
            )
        )

        self.status_label.config(
            text=self.turn_message
        )

    def _update_hover_panel(self) -> None:
        """
        Update the Stage 4 edge-information display.

        If no edge is highlighted, show instructions. If an edge is
        highlighted, show its endpoints, direction, depth, distance from
        the pointer, and its position in the candidate list.
        """
        if not hasattr(
            self,
            "hover_value_label",
        ):
            # This makes the method safe if redraw occurs before the
            # side-panel widgets have finished being created.
            return

        if self.hovered_edge_key is None:
            self.hover_value_label.config(
                text=(
                    "No edge selected\n"
                    "Move the pointer near a line."
                ),
                fg=self.MUTED_TEXT_COLOUR,
            )
            return

        edge = self.board.edges.get(
            self.hovered_edge_key
        )

        if edge is None:
            self.hover_value_label.config(
                text="Highlighted edge is unavailable.",
                fg=self.MUTED_TEXT_COLOUR,
            )
            return

        point_a, point_b = edge.key

        candidate_count = len(
            self.hover_candidates
        )

        selected_candidate: Optional[
            EdgeCandidate
        ] = None

        if (
            candidate_count > 0
            and 0
            <= self.hover_candidate_index
            < candidate_count
        ):
            candidate = self.hover_candidates[
                self.hover_candidate_index
            ]

            if (
                candidate.edge_key
                == self.hovered_edge_key
            ):
                selected_candidate = candidate

        if selected_candidate is None:
            selected_candidate = next(
                (
                    candidate
                    for candidate
                    in self.hover_candidates
                    if candidate.edge_key
                    == self.hovered_edge_key
                ),
                None,
            )

        if selected_candidate is None:
            distance_text = "Distance: unavailable"
            depth_text = "Depth: unavailable"
        else:
            distance_text = (
                f"Distance: "
                f"{selected_candidate.distance:.1f} px"
            )

            depth_text = (
                f"Depth: "
                f"{selected_candidate.depth:.3f}"
            )

        if candidate_count > 1:
            candidate_text = (
                f"Candidate "
                f"{self.hover_candidate_index + 1}"
                f" of {candidate_count}\n"
                "Press Tab to cycle"
            )
        else:
            candidate_text = "Single candidate"

        owner_text = (
            "Unclaimed"
            if edge.owner is None
            else f"Owner: {edge.owner}"
        )

        self.hover_value_label.config(
            text=(
                f"From: {point_a}\n"
                f"To:   {point_b}\n"
                f"Axis: {edge.axis}\n"
                f"{owner_text}\n"
                f"{distance_text}\n"
                f"{depth_text}\n"
                f"{candidate_text}"
            ),
            fg=self.HOVER_COLOUR,
        )


    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # Stage 3 events and camera commands
    # ------------------------------------------------------------------

    def _bind_events(self) -> None:
        """
        Bind Stage 5 camera, selection and game commands.
        """
        self.canvas.bind(
            "<Configure>",
            self._on_canvas_resize,
        )

        # Left button: click or X/Y rotation.
        self.canvas.bind(
            "<ButtonPress-1>",
            self._on_left_press,
        )

        self.canvas.bind(
            "<B1-Motion>",
            self._on_left_drag,
        )

        self.canvas.bind(
            "<ButtonRelease-1>",
            self._on_left_release,
        )

        # Right button: Z rotation.
        self.canvas.bind(
            "<ButtonPress-3>",
            self._on_right_press,
        )

        self.canvas.bind(
            "<B3-Motion>",
            self._on_right_drag,
        )

        self.canvas.bind(
            "<ButtonRelease-3>",
            self._on_drag_release,
        )

        # Mouse wheel.
        self.canvas.bind(
            "<MouseWheel>",
            self._on_mouse_wheel,
        )

        self.canvas.bind(
            "<Button-4>",
            self._on_mouse_wheel,
        )

        self.canvas.bind(
            "<Button-5>",
            self._on_mouse_wheel,
        )

        # Hover detection.
        self.canvas.bind(
            "<Motion>",
            self._on_mouse_motion,
        )

        self.canvas.bind(
            "<Leave>",
            self._on_mouse_leave,
        )

        # Camera keys.
        for key in ("r", "R"):
            self.root.bind(
                f"<KeyPress-{key}>",
                self._on_reset_key,
            )

        for key in (
            "x",
            "X",
            "y",
            "Y",
            "z",
            "Z",
        ):
            self.root.bind(
                f"<KeyPress-{key}>",
                self._on_axis_key,
            )

        # Game keys.
        self.root.bind(
            "<KeyPress-Tab>",
            self._on_cycle_candidate,
        )

        self.root.bind(
            "<Return>",
            self._on_confirm_key,
        )

        self.root.bind(
            "<KP_Enter>",
            self._on_confirm_key,
        )

        self.root.bind(
            "<BackSpace>",
            self._on_cancel_key,
        )

        # Escape ends the current game.
        self.root.bind(
            "<Escape>",
            self._on_end_game_key,
        )


        self.root.bind(
            "<KeyPress-c>",
            self._on_toggle_cube_badges,
        )

        self.root.bind(
            "<KeyPress-C>",
            self._on_toggle_cube_badges,
        )


        self.canvas.focus_set()

    def _on_canvas_resize(
        self,
        event: tk.Event,
    ) -> None:
        """
        Request a redraw after the Canvas has changed size.
        """
        self._request_redraw(
            delay_ms=20
        )

    def _on_left_press(
        self,
        event: tk.Event,
    ) -> None:
        """
        Start a possible click or X/Y camera drag.
        """
        self.drag_mode = "left-pending"

        self.left_press_position = (
            event.x,
            event.y,
        )

        self.last_mouse_position = (
            event.x,
            event.y,
        )

        self.mouse_position = (
            event.x,
            event.y,
        )

        self.canvas.focus_set()

    def _on_left_drag(
        self,
        event: tk.Event,
    ) -> None:
        """
        Rotate only after movement exceeds the click threshold.
        """
        if (
            self.drag_mode
            not in {"left-pending", "orbit"}
            or self.last_mouse_position is None
            or self.left_press_position is None
        ):
            return

        if self.drag_mode == "left-pending":
            movement = math.hypot(
                event.x
                - self.left_press_position[0],
                event.y
                - self.left_press_position[1],
            )

            if (
                movement
                < self.CLICK_DRAG_THRESHOLD
            ):
                return

            self.drag_mode = "orbit"
            self.view_description = "Free view"

        last_x, last_y = (
            self.last_mouse_position
        )

        self.camera.orbit(
            delta_x=event.x - last_x,
            delta_y=event.y - last_y,
        )

        self.last_mouse_position = (
            event.x,
            event.y,
        )

        self.mouse_position = (
            event.x,
            event.y,
        )

        self._request_redraw()


    def _on_left_release(
        self,
        event: tk.Event,
    ) -> None:
        """
        Finish a camera drag or treat a stationary press as a click.
        """
        was_click = (
            self.drag_mode == "left-pending"
        )

        self.drag_mode = None
        self.last_mouse_position = None
        self.left_press_position = None

        self.mouse_position = (
            event.x,
            event.y,
        )

        # Recalculate the projected positions before selecting.
        self.redraw()

        self._update_hovered_edge(
            mouse_x=event.x,
            mouse_y=event.y,
            preserve_candidate=not was_click,
        )

        if was_click:
            self._select_hovered_edge()
            
            
            
    def _on_drag_release(
        self,
        event: tk.Event,
    ) -> None:
        """
        Finish a right-button camera roll and recalculate the vertex
        beneath the pointer using the new projected coordinates.
        """
        self.drag_mode = None
        self.last_mouse_position = None

        self.mouse_position = (
            event.x,
            event.y,
        )

        # The camera movement changed the projected position of every
        # vertex, so perform an immediate redraw first.
        self.redraw()

        if (
            not self.game_ended
            and self.current_player == "human"
        ):
            self._update_hovered_vertex(
                mouse_x=event.x,
                mouse_y=event.y,
                preserve_candidate=False,
            )

        self._request_redraw()

    def _select_hovered_edge(self) -> None:
        """
        Copy the highlighted edge into the pending-move preview.

        Clicking the same pending edge a second time confirms it.
        """
        if self.game_ended:
            self.turn_message = (
                "The game has ended. "
                "Select New game to play again."
            )
            self._request_redraw()
            return

        if self.current_player != "human":
            self.turn_message = (
                "Please wait for the computer move."
            )
            self._request_redraw()
            return

        if self.hovered_edge_key is None:
            self.turn_message = (
                "No unclaimed edge is close "
                "enough to the pointer."
            )
            self._request_redraw()
            return

        edge = self.board.edges[
            self.hovered_edge_key
        ]

        if edge.is_claimed:
            self.turn_message = (
                "That edge has already been claimed."
            )
            self._request_redraw()
            return

        if (
            self.pending_edge_key
            == edge.key
        ):
            self.confirm_pending_move()
            return

        self.pending_edge_key = edge.key

        self.turn_message = (
            "Move previewed. Press Enter, "
            "click Confirm, or click the "
            "same edge again."
        )

        self._request_redraw()

    def confirm_pending_move(self) -> None:
        """
        Commit the human's pending edge and continue the turn cycle.
        """
        if (
            self.game_ended
            or self.current_player != "human"
            or self.pending_edge_key is None
        ):
            return

        edge_key = self.pending_edge_key
        self.pending_edge_key = None

        edge = self.board.edges.get(
            edge_key
        )

        if (
            edge is None
            or edge.is_claimed
        ):
            self.turn_message = (
                "That edge is no longer available."
            )
            self._request_redraw()
            return

        result = self._apply_move(
            edge_key=edge_key,
            player="human",
        )

        self._continue_after_move(
            result
        )

    def cancel_pending_move(self) -> None:
        """
        Cancel the preview without changing the board.
        """
        if self.pending_edge_key is None:
            return

        self.pending_edge_key = None
        self.turn_message = (
            "Move preview cancelled."
        )

        self._request_redraw()

    def _apply_move(
        self,
        edge_key: EdgeKey,
        player: str,
    ) -> MoveResult:
        """
        Claim one edge and create a readable result message.
        """
        point_a, point_b = edge_key

        result = self.board.claim_edge(
            point_a,
            point_b,
            player,
        )

        self.last_move_result = result

        player_name = (
            "You"
            if player == "human"
            else "Computer"
        )

        message = (
            f"{player_name} claimed "
            f"{edge_key}."
        )

        if result.face_points_scored:
            face_word = (
                "face"
                if result.face_points_scored == 1
                else "faces"
            )

            message += (
                f" {result.face_points_scored} "
                f"{face_word} completed."
            )

        if result.cube_bonus_scored:
            message += (
                f" Cube bonus: "
                f"{result.cube_bonus_scored}."
            )

        self.turn_message = message

        return result

    def _continue_after_move(
        self,
        result: MoveResult,
    ) -> None:
        """
        Apply extra-turn rules, switch player, or finish the game.
        """
        self.hovered_edge_key = None
        self.hover_candidates = []
        self.hover_candidate_index = 0

        if self.board.game_is_over:
            self.end_game(
                reason="Board complete."
            )
            return

        if result.earns_extra_turn:
            self.current_player = (
                result.player
            )

            self.turn_message += (
                " Extra turn awarded."
            )

        else:
            self.current_player = (
                "computer"
                if result.player == "human"
                else "human"
            )

        self._request_redraw()

        if self.current_player == "computer":
            self._schedule_computer_turn()

    def _schedule_computer_turn(
        self,
        delay_ms: Optional[int] = None,
    ) -> None:
        """
        Schedule one computer move without blocking Tkinter.
        """
        if self.game_ended:
            return

        if self.computer_after_id is not None:
            self.root.after_cancel(
                self.computer_after_id
            )

        if delay_ms is None:
            delay_ms = (
                self.COMPUTER_DELAY_MS
            )

        self.computer_after_id = (
            self.root.after(
                delay_ms,
                self._computer_turn,
            )
        )

    def _computer_turn(self) -> None:
        """
        Choose and apply one deterministic computer move.
        """
        self.computer_after_id = None

        if (
            self.game_ended
            or self.current_player
            != "computer"
        ):
            return

        edge_key = choose_computer_edge(
            self.board
        )

        if edge_key is None:
            self.end_game(
                reason="No legal moves remain."
            )
            return

        result = self._apply_move(
            edge_key=edge_key,
            player="computer",
        )

        self._continue_after_move(
            result
        )

    def _on_confirm_key(
        self,
        event: tk.Event,
    ) -> str:
        """
        Confirm the pending move with Enter.
        """
        self.confirm_pending_move()
        return "break"

    def _on_cancel_key(
        self,
        event: tk.Event,
    ) -> str:
        """
        Cancel the pending preview with Backspace.
        """
        self.cancel_pending_move()
        return "break"

    def _on_end_game_key(
        self,
        event: tk.Event,
    ) -> str:
        """
        End the active game when Escape is pressed.
        """
        self.end_game(
            reason="Game ended by player."
        )

        return "break"

    def end_game(
        self,
        reason: str = "Game ended by player.",
    ) -> None:
        """
        Stop play, cancel callbacks and display the current result.

        Escape calls this function. The Tkinter window remains open so
        the finished board can still be inspected.
        """
        if self.computer_after_id is not None:
            self.root.after_cancel(
                self.computer_after_id
            )
            self.computer_after_id = None

        self.game_ended = True
        self.current_player = None
        self.pending_edge_key = None

        self.hovered_edge_key = None
        self.hover_candidates = []
        self.hover_candidate_index = 0

        human_total = (
            self.board.scores["human"]
            + self.board.cube_bonuses["human"]
        )

        computer_total = (
            self.board.scores["computer"]
            + self.board.cube_bonuses[
                "computer"
            ]
        )

        if human_total > computer_total:
            result_text = "You are leading."

        elif computer_total > human_total:
            result_text = (
                "Computer is leading."
            )

        else:
            result_text = (
                "The score is tied."
            )

        self.turn_message = (
            f"{reason} {result_text} "
            f"Final score "
            f"{human_total}-{computer_total}."
        )

        self._request_redraw()

    def new_game(self) -> None:
        """
        Reset ownership, scores, turn state and pending callbacks.
        """
        if self.computer_after_id is not None:
            self.root.after_cancel(
                self.computer_after_id
            )
            self.computer_after_id = None

        self.board.reset_game()

        self.current_player = "human"
        self.pending_edge_key = None
        self.last_move_result = None
        self.game_ended = False

        self.hovered_edge_key = None
        self.hover_candidates = []
        self.hover_candidate_index = 0

        self.turn_message = (
            "New game started. Your turn."
        )

        self._request_redraw()


    def _on_right_press(
        self,
        event: tk.Event,
    ) -> None:
        """
        Begin a Z-axis roll operation.
        """
        self.drag_mode = "roll"

        self.last_mouse_position = (
            event.x,
            event.y,
        )

        self.view_description = "Free view"
        self.canvas.focus_set()

    def _on_right_drag(
        self,
        event: tk.Event,
    ) -> None:
        """
        Rotate around Z as the right mouse button is dragged.
        """
        if (
            self.drag_mode != "roll"
            or self.last_mouse_position is None
        ):
            return

        last_x, _ = self.last_mouse_position

        delta_x = event.x - last_x

        self.camera.roll(
            delta_x=delta_x
        )

        self.last_mouse_position = (
            event.x,
            event.y,
        )

        self._request_redraw()

    def _on_drag_release(
        self,
        event: tk.Event,
    ) -> None:
        """
        End the camera drag and recalculate the edge beneath the pointer.
        """
        self.drag_mode = None
        self.last_mouse_position = None

        self.mouse_position = (
            event.x,
            event.y,
        )

        # The projected coordinates have changed during the drag, so
        # perform one immediate redraw before recalculating the hover.
        self.redraw()

        self._update_hovered_edge(
            mouse_x=event.x,
            mouse_y=event.y,
            preserve_candidate=False,
        )

    def _on_mouse_motion(
        self,
        event: tk.Event,
    ) -> None:
        """
        Update the highlighted edge as the pointer moves.

        Highlighting is suspended while the camera is being dragged,
        because the projected edge positions are moving continuously.
        """
        self.mouse_position = (
            event.x,
            event.y,
        )

        if self.drag_mode is not None:
            return

        self._update_hovered_edge(
            mouse_x=event.x,
            mouse_y=event.y,
            preserve_candidate=False,
        )

    def _on_mouse_leave(
        self,
        event: tk.Event,
    ) -> None:
        """
        Remove the hover highlight when the pointer leaves the Canvas.
        """
        self.mouse_position = None
        self.hovered_edge_key = None
        self.hover_candidates = []
        self.hover_candidate_index = 0

        self._request_redraw()

    def _on_cycle_candidate(
        self,
        event: tk.Event,
    ) -> str:
        """
        Cycle through edges that overlap near the pointer.

        This makes hidden or obscured edges accessible without requiring
        the player to find a different camera angle.
        """
        if not self.hover_candidates:
            return "break"

        self.hover_candidate_index = (
            self.hover_candidate_index + 1
        ) % len(self.hover_candidates)

        self.hovered_edge_key = (
            self.hover_candidates[
                self.hover_candidate_index
            ].edge_key
        )

        self._request_redraw()

        return "break"


    def _on_mouse_wheel(
        self,
        event: tk.Event,
    ) -> str:
        """
        Zoom in or out using Windows, macOS or Linux wheel events.
        """
        steps = (
            Camera3D.wheel_steps_from_values(
                delta=getattr(
                    event,
                    "delta",
                    0.0,
                ),
                button_number=getattr(
                    event,
                    "num",
                    None,
                ),
            )
        )

        if steps != 0.0:
            self.camera.zoom_by_steps(
                steps
            )

            self._request_redraw()

        return "break"

    def _on_reset_key(
        self,
        event: tk.Event,
    ) -> str:
        """
        Handle the R keyboard shortcut.
        """
        self.reset_camera()
        return "break"

    def _on_axis_key(
        self,
        event: tk.Event,
    ) -> str:
        """
        Handle the X, Y and Z keyboard shortcuts.
        """
        self.snap_to_axis(
            event.keysym.upper()
        )

        return "break"


    def _build_camera_buttons(
        self,
    ) -> None:
        """
        Build axis, reset and dedicated zoom controls.
        """
        button_frame = tk.Frame(
            self.side_panel,
            bg=self.PANEL_COLOUR,
        )
        button_frame.pack(
            fill=tk.X,
            padx=16,
            pady=(6, 0),
        )

        axis_buttons = (
            (
                "X",
                self.AXIS_X_COLOUR,
            ),
            (
                "Y",
                self.AXIS_Y_COLOUR,
            ),
            (
                "Z",
                self.AXIS_Z_COLOUR,
            ),
        )

        for axis, colour in axis_buttons:
            tk.Button(
                button_frame,
                text=axis,
                command=(
                    lambda selected_axis=axis:
                    self.snap_to_axis(
                        selected_axis
                    )
                ),
                font=(
                    "Segoe UI",
                    9,
                    "bold",
                ),
                fg="#FFFFFF",
                bg=colour,
                activebackground=colour,
                activeforeground="#FFFFFF",
                relief=tk.FLAT,
                bd=0,
                width=3,
                cursor="hand2",
                takefocus=True,
            ).pack(
                side=tk.LEFT,
                padx=3,
            )

        tk.Button(
            button_frame,
            text="−",
            command=self.zoom_out,
            font=(
                "Segoe UI",
                11,
                "bold",
            ),
            fg=self.TEXT_COLOUR,
            bg="#2B394C",
            activebackground="#36485F",
            activeforeground="#FFFFFF",
            relief=tk.FLAT,
            bd=0,
            width=3,
            cursor="hand2",
        ).pack(
            side=tk.LEFT,
            padx=3,
        )

        tk.Button(
            button_frame,
            text="+",
            command=self.zoom_in,
            font=(
                "Segoe UI",
                11,
                "bold",
            ),
            fg=self.TEXT_COLOUR,
            bg="#2B394C",
            activebackground="#36485F",
            activeforeground="#FFFFFF",
            relief=tk.FLAT,
            bd=0,
            width=3,
            cursor="hand2",
        ).pack(
            side=tk.LEFT,
            padx=3,
        )

        tk.Button(
            button_frame,
            text="Reset",
            command=self.reset_camera,
            font=(
                "Segoe UI",
                9,
                "bold",
            ),
            fg=self.TEXT_COLOUR,
            bg="#2B394C",
            activebackground="#36485F",
            activeforeground="#FFFFFF",
            relief=tk.FLAT,
            bd=0,
            width=6,
            cursor="hand2",
        ).pack(
            side=tk.LEFT,
            padx=3,
        )


    def reset_camera(
        self,
    ) -> None:
        """
        Restore the default rotation and board-specific initial zoom.
        """
        self.camera.reset()

        self.camera.set_zoom(
            self._initial_zoom_for_board()
        )

        self.view_description = (
            "Free view"
        )

        self._request_redraw()


    def zoom_in(
        self,
    ) -> None:
        """
        Zoom the game view inward by one standard camera step.
        """
        self.camera.zoom_by_steps(
            1.0
        )

        self._request_redraw()

    def zoom_out(
        self,
    ) -> None:
        """
        Zoom the game view outward by one standard camera step.
        """
        self.camera.zoom_by_steps(
            -1.0
        )

        self._request_redraw()

    def _request_redraw(
        self,
        delay_ms: int = 0,
    ) -> None:
        """
        Schedule a Canvas redraw.

        If a redraw is already waiting, cancel it. This prevents many
        redraws accumulating during rapid dragging or resizing.
        """
        if self.redraw_after_id is not None:
            self.root.after_cancel(
                self.redraw_after_id
            )

        self.redraw_after_id = (
            self.root.after(
                delay_ms,
                self.redraw,
            )
        )

    # ------------------------------------------------------------------
    # Stage 4 edge detection
    # ------------------------------------------------------------------

    def find_edge_candidates(
        self,
        mouse_x: float,
        mouse_y: float,
        maximum_distance: Optional[
            float
        ] = None,
    ) -> List[EdgeCandidate]:
        """
        Return nearby unclaimed edges while the human may move.
        """
        if (
            self.game_ended
            or self.current_player != "human"
        ):
            return []

        if maximum_distance is None:
            maximum_distance = (
                self.EDGE_PICK_DISTANCE
            )

        candidates: List[
            EdgeCandidate
        ] = []

        for (
            edge_key,
            edge,
        ) in self.board.edges.items():
            if edge.is_claimed:
                continue

            projected_a = (
                self.projected_points.get(
                    edge.point_a
                )
            )

            projected_b = (
                self.projected_points.get(
                    edge.point_b
                )
            )

            if (
                projected_a is None
                or projected_b is None
            ):
                continue

            (
                distance,
                segment_position,
            ) = distance_to_line_segment(
                point_x=mouse_x,
                point_y=mouse_y,
                start_x=projected_a.screen_x,
                start_y=projected_a.screen_y,
                end_x=projected_b.screen_x,
                end_y=projected_b.screen_y,
            )

            if distance > maximum_distance:
                continue

            depth = (
                projected_a.depth
                + segment_position
                * (
                    projected_b.depth
                    - projected_a.depth
                )
            )

            candidates.append(
                EdgeCandidate(
                    edge_key=edge_key,
                    distance=distance,
                    depth=depth,
                    segment_position=(
                        segment_position
                    ),
                )
            )

        candidates.sort(
            key=lambda candidate: (
                candidate.distance,
                candidate.depth,
                candidate.edge_key,
            )
        )

        return candidates

    def choose_front_candidate(
        self,
        candidates: List[EdgeCandidate],
    ) -> Optional[EdgeCandidate]:
        """
        Choose the most appropriate candidate.

        If several candidates are nearly the same distance from the
        pointer, prefer the candidate nearest to the camera.
        """
        if not candidates:
            return None

        minimum_distance = min(
            candidate.distance
            for candidate in candidates
        )

        close_candidates = [
            candidate
            for candidate in candidates
            if candidate.distance
            <= (
                minimum_distance
                + self.EDGE_DISTANCE_TOLERANCE
            )
        ]

        return min(
            close_candidates,
            key=lambda candidate: (
                candidate.depth,
                candidate.distance,
                candidate.edge_key,
            ),
        )

    def _update_hovered_edge(
        self,
        mouse_x: float,
        mouse_y: float,
        preserve_candidate: bool = False,
    ) -> None:
        """
        Recalculate the edge currently beneath the pointer.
        """
        old_hovered_edge = self.hovered_edge_key

        candidates = self.find_edge_candidates(
            mouse_x=mouse_x,
            mouse_y=mouse_y,
        )

        self.hover_candidates = candidates

        if not candidates:
            self.hovered_edge_key = None
            self.hover_candidate_index = 0

        elif (
            preserve_candidate
            and old_hovered_edge is not None
            and any(
                candidate.edge_key
                == old_hovered_edge
                for candidate in candidates
            )
        ):
            self.hovered_edge_key = (
                old_hovered_edge
            )

            self.hover_candidate_index = next(
                index
                for index, candidate
                in enumerate(candidates)
                if candidate.edge_key
                == old_hovered_edge
            )

        else:
            selected_candidate = (
                self.choose_front_candidate(
                    candidates
                )
            )

            if selected_candidate is None:
                self.hovered_edge_key = None
                self.hover_candidate_index = 0
            else:
                self.hovered_edge_key = (
                    selected_candidate.edge_key
                )

                self.hover_candidate_index = (
                    candidates.index(
                        selected_candidate
                    )
                )

        if self.hovered_edge_key != old_hovered_edge:
            self._request_redraw()

    # ------------------------------------------------------------------
    # Projection
    # ------------------------------------------------------------------

    def calculate_projected_points(
        self,
    ) -> Dict[Point3D, ProjectedPoint]:
        """
        Project every point in the board.
        """
        width = max(
            self.canvas.winfo_width(),
            self.MIN_CANVAS_WIDTH,
        )

        height = max(
            self.canvas.winfo_height(),
            self.MIN_CANVAS_HEIGHT,
        )

        dimensions = (
            self.board.x_cells,
            self.board.y_cells,
            self.board.z_cells,
        )

        return {
            point_key: self.camera.project(
                point=point_key,
                board_dimensions=dimensions,
                canvas_width=width,
                canvas_height=height,
            )
            for point_key in self.board.points
        }

    def edge_depth(
        self,
        edge: Edge,
    ) -> float:
        """
        Return the average camera depth of the edge's endpoints.
        """
        point_a = self.projected_points[edge.point_a]
        point_b = self.projected_points[edge.point_b]

        return (point_a.depth + point_b.depth) / 2.0

    def point_depth(
        self,
        point_key: Point3D,
    ) -> float:
        return self.projected_points[point_key].depth

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------

    def redraw(self) -> None:
        """
        Redraw the complete Stage 5 board and information panel.
        """
        self.redraw_after_id = None

        self.canvas.delete("all")

        self.projected_points = (
            self.calculate_projected_points()
        )

        # ----------------------------------------------------------
        # Recalculate hover selection
        # ----------------------------------------------------------

        if (
            self.mouse_position is not None
            and self.drag_mode is None
            and not self.game_ended
            and self.current_player == "human"
        ):
            mouse_x, mouse_y = (
                self.mouse_position
            )

            candidates = (
                self.find_edge_candidates(
                    mouse_x=mouse_x,
                    mouse_y=mouse_y,
                )
            )

            self.hover_candidates = candidates

            matching_indices = [
                index
                for index, candidate
                in enumerate(candidates)
                if candidate.edge_key
                == self.hovered_edge_key
            ]

            if matching_indices:
                self.hover_candidate_index = (
                    matching_indices[0]
                )

            else:
                selected = (
                    self.choose_front_candidate(
                        candidates
                    )
                )

                self.hovered_edge_key = (
                    None
                    if selected is None
                    else selected.edge_key
                )

                self.hover_candidate_index = (
                    0
                    if selected is None
                    else candidates.index(
                        selected
                    )
                )

        else:
            self.hovered_edge_key = None
            self.hover_candidates = []
            self.hover_candidate_index = 0

        # ----------------------------------------------------------
        # Draw board
        # ----------------------------------------------------------

        self._draw_background_grid()
        self._draw_owned_faces()
        self._draw_edges()
        self._draw_points()
        self._draw_canvas_labels()

        # ----------------------------------------------------------
        # Update panel
        # ----------------------------------------------------------

        self._update_camera_panel()
        self._update_game_panel()

    def _draw_background_grid(self) -> None:
        """
        Draw a subtle 2D background grid.

        This is decorative and is not part of the playable lattice.
        """
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()

        spacing = 40
        colour = "#141D2B"

        for x in range(0, width, spacing):
            self.canvas.create_line(
                x,
                0,
                x,
                height,
                fill=colour,
                width=1,
            )

        for y in range(0, height, spacing):
            self.canvas.create_line(
                0,
                y,
                width,
                y,
                fill=colour,
                width=1,
            )

    def _draw_edges(self) -> None:
        """
        Draw normal edges first and preview/highlight edges last.
        """
        sorted_edges = sorted(
            self.board.edges.values(),
            key=self.edge_depth,
            reverse=True,
        )

        special_keys = {
            key
            for key in (
                self.pending_edge_key,
                self.hovered_edge_key,
            )
            if key is not None
        }

        for edge in sorted_edges:
            if edge.key in special_keys:
                continue

            self._draw_single_edge(
                edge=edge
            )

        if self.pending_edge_key is not None:
            pending_edge = (
                self.board.edges.get(
                    self.pending_edge_key
                )
            )

            if pending_edge is not None:
                self._draw_single_edge(
                    edge=pending_edge,
                    pending=True,
                )

        if (
            self.hovered_edge_key is not None
            and self.hovered_edge_key
            != self.pending_edge_key
        ):
            hovered_edge = (
                self.board.edges.get(
                    self.hovered_edge_key
                )
            )

            if hovered_edge is not None:
                self._draw_single_edge(
                    edge=hovered_edge,
                    highlighted=True,
                )


    def _draw_owned_faces(self) -> None:
        """
        Draw completed faces behind the wireframe.
        """
        owned_faces = [
            face
            for face
            in self.board.faces.values()
            if face.owner is not None
        ]

        owned_faces.sort(
            key=lambda face: sum(
                self.projected_points[
                    point
                ].depth
                for point
                in face.ordered_points
            ) / 4.0,
            reverse=True,
        )

        for face in owned_faces:
            coordinates: List[
                float
            ] = []

            for point in (
                face.ordered_points
            ):
                projected = (
                    self.projected_points[
                        point
                    ]
                )

                coordinates.extend(
                    (
                        projected.screen_x,
                        projected.screen_y,
                    )
                )

            fill = (
                self.HUMAN_FACE_COLOUR
                if face.owner == "human"
                else self.COMPUTER_FACE_COLOUR
            )

            self.canvas.create_polygon(
                *coordinates,
                fill=fill,
                outline="",
                stipple="gray25",
                tags=(
                    "owned_face",
                    face.owner,
                ),
            )


    def _draw_single_edge(
        self,
        edge: Edge,
        highlighted: bool = False,
        pending: bool = False,
    ) -> None:
        """
        Draw one unclaimed, claimed, highlighted or pending edge.
        """
        point_a = self.projected_points[
            edge.point_a
        ]

        point_b = self.projected_points[
            edge.point_b
        ]

        if pending:
            outer_colour = (
                self.PENDING_GLOW_COLOUR
            )
            inner_colour = (
                self.PENDING_EDGE_COLOUR
            )
            outer_width = 12
            inner_width = (
                self.HOVER_EDGE_WIDTH
            )
            state_tag = "pending_edge"

        elif highlighted:
            outer_colour = (
                self.HOVER_GLOW_COLOUR
            )
            inner_colour = (
                self.HOVER_COLOUR
            )
            outer_width = 12
            inner_width = (
                self.HOVER_EDGE_WIDTH
            )
            state_tag = "hovered_edge"

        elif edge.owner == "human":
            outer_colour = (
                self.EDGE_OUTLINE_COLOUR
            )
            inner_colour = (
                self.HUMAN_EDGE_COLOUR
            )
            outer_width = 9
            inner_width = (
                self.CLAIMED_EDGE_WIDTH
            )
            state_tag = "human_edge"

        elif edge.owner == "computer":
            outer_colour = (
                self.EDGE_OUTLINE_COLOUR
            )
            inner_colour = (
                self.COMPUTER_EDGE_COLOUR
            )
            outer_width = 9
            inner_width = (
                self.CLAIMED_EDGE_WIDTH
            )
            state_tag = "computer_edge"

        else:
            outer_colour = (
                self.EDGE_OUTLINE_COLOUR
            )
            inner_colour = (
                self._edge_colour(
                    edge.axis
                )
            )
            outer_width = 7
            inner_width = (
                self.NORMAL_EDGE_WIDTH
            )
            state_tag = "unclaimed_edge"

        tags = (
            "lattice_edge",
            state_tag,
            edge.axis,
        )

        self.canvas.create_line(
            point_a.screen_x,
            point_a.screen_y,
            point_b.screen_x,
            point_b.screen_y,
            fill=outer_colour,
            width=outer_width,
            capstyle=tk.ROUND,
            tags=tags,
        )

        self.canvas.create_line(
            point_a.screen_x,
            point_a.screen_y,
            point_b.screen_x,
            point_b.screen_y,
            fill=inner_colour,
            width=inner_width,
            capstyle=tk.ROUND,
            tags=tags,
        )

    def _draw_points(self) -> None:
        """
        Draw distant points first and nearer points last.
        """
        sorted_points = sorted(
            self.board.points,
            key=self.point_depth,
            reverse=True,
        )

        for point_key in sorted_points:
            projected = self.projected_points[point_key]

            # Slightly vary diameter by depth to reinforce perspective.
            radius = self._point_radius(projected.depth)

            self.canvas.create_oval(
                projected.screen_x - radius - 1,
                projected.screen_y - radius - 1,
                projected.screen_x + radius + 1,
                projected.screen_y + radius + 1,
                fill=self.POINT_OUTLINE_COLOUR,
                outline="",
                tags=("lattice_point_outline",),
            )

            self.canvas.create_oval(
                projected.screen_x - radius,
                projected.screen_y - radius,
                projected.screen_x + radius,                            
                projected.screen_y + radius,
                fill=self.POINT_COLOUR,
                outline="#FFFFFF",
                width=1,
                tags=("lattice_point",),
            )

    def _draw_canvas_labels(self) -> None:
        """
        Draw Stage 5 view and turn instructions.
        """
        self.canvas.create_text(
            18,
            18,
            anchor="nw",
            text=(
                self.view_description.upper()
            ),
            font=("Segoe UI", 10, "bold"),
            fill=self.MUTED_TEXT_COLOUR,
        )

        if self.game_ended:
            instruction = (
                "GAME ENDED  •  "
                "Select New game to restart."
            )
            colour = (
                self.PENDING_EDGE_COLOUR
            )

        elif self.current_player == "human":
            instruction = (
                "YOUR TURN  •  "
                "Click to preview, "
                "Enter to confirm, "
                "Backspace to cancel, "
                "Esc to end."
            )
            colour = (
                self.HUMAN_EDGE_COLOUR
            )

        else:
            instruction = (
                "COMPUTER TURN  •  "
                "Please wait."
            )
            colour = (
                self.COMPUTER_EDGE_COLOUR
            )

        self.canvas.create_text(
            18,
            40,
            anchor="nw",
            text=instruction,
            font=("Segoe UI", 9, "bold"),
            fill=colour,
        )



    def _edge_colour(
        self,
        axis: str,
    ) -> str:
        colours = {
            "X": self.AXIS_X_COLOUR,
            "Y": self.AXIS_Y_COLOUR,
            "Z": self.AXIS_Z_COLOUR,
        }

        return colours.get(
            axis,
            self.EDGE_COLOUR,
        )

    def _on_toggle_cube_badges(
        self,
        event: tk.Event,
    ) -> str:
        """
        Toggle all cube-centre status badges.
        """
        self.show_cube_badges = (
            not self.show_cube_badges
        )

        visibility = (
            "shown"
            if self.show_cube_badges
            else "hidden"
        )

        self.turn_message = (
            f"Cube status badges {visibility}."
        )

        self._request_redraw()

        return "break"




    @staticmethod
    def _point_radius(
        depth: float,
    ) -> float:
        """
        Make nearer points slightly larger.

        For the current board this normally gives radii between
        approximately 4 and 6 pixels.
        """
        radius = 5.0 - depth * 0.35
        return max(3.5, min(6.5, radius))

@dataclass(frozen=True)
class VertexCandidate:
    """
    One selectable lattice vertex near the mouse pointer.
    """

    point: Point3D
    distance: float
    depth: float


def choose_computer_face(
    board: Lattice3D,
) -> Optional[FaceKey]:
    """
    Choose a deterministic move using the active scoring table.

    Priorities:

    1. Gain the largest immediate score increase.
    2. Deny the largest immediate human score increase.
    3. Affect as many still-relevant cubes as possible.
    4. Advance cubes where the computer already has more faces.
    5. Restrict cubes where the human already has more faces.
    6. Use face-key ordering as a deterministic tie-breaker.
    """
    available_faces = sorted(
        board.available_faces()
    )

    if not available_faces:
        return None

    def move_rank(
        face_key: FaceKey,
    ) -> Tuple[
        int,
        int,
        int,
        int,
        int,
        FaceKey,
    ]:
        face = board.faces[
            face_key
        ]

        immediate_points = (
            board.face_score_increment(
                face_key,
                "computer",
            )
        )

        human_points_denied = (
            board.face_score_increment(
                face_key,
                "human",
            )
        )

        relevant_cubes = 0
        computer_progress = 0
        human_pressure = 0

        for cube_key in face.cube_keys:
            counts = (
                board.cube_face_counts(
                    cube_key
                )
            )

            unclaimed = (
                board.cube_unclaimed_face_count(
                    cube_key
                )
            )

            if unclaimed > 0:
                relevant_cubes += 1

            computer_progress += (
                counts["computer"]
                * counts["computer"]
            )

            human_pressure += (
                counts["human"]
                * counts["human"]
            )

        return (
            -immediate_points,
            -human_points_denied,
            -relevant_cubes,
            -computer_progress,
            -human_pressure,
            face_key,
        )

    return min(
        available_faces,
        key=move_rank,
    )

    def cube_is_decided(
        cube_key: CubeKey,
    ) -> bool:
        """
        A secured cube or completed 3-3 tie no longer needs strategic
        attention.
        """
        return (
            board.cube_owner(cube_key)
            is not None
            or board.is_cube_tied(cube_key)
        )

    def move_rank(
        face_key: FaceKey,
    ) -> Tuple[
        int,
        int,
        int,
        int,
        int,
        int,
        FaceKey,
    ]:
        """
        Return a tuple suitable for min().

        Desirable values are negated so that a stronger move has a
        smaller tuple.
        """
        cubes_secured = 0
        immediate_human_wins_blocked = 0
        live_cubes_touched = 0
        computer_progress = 0
        human_pressure = 0
        decided_cubes_touched = 0

        face = board.faces[
            face_key
        ]

        for cube_key in face.cube_keys:
            if cube_is_decided(
                cube_key
            ):
                decided_cubes_touched += 1
                continue

            live_cubes_touched += 1

            counts = board.cube_face_counts(
                cube_key
            )

            computer_faces = counts[
                "computer"
            ]

            human_faces = counts[
                "human"
            ]

            # The proposed move would become the computer's next face.
            if computer_faces == 3:
                cubes_secured += 1

            # If the human already owns three faces, claiming this face
            # prevents the human from using it as their fourth face.
            if human_faces == 3:
                immediate_human_wins_blocked += 1

            # Reward moves that build a promising still-live cube.
            # Three existing faces are most valuable, then two, then one.
            computer_progress += (
                computer_faces
                * computer_faces
            )

            # Reward disruption of a strong human position.
            human_pressure += (
                human_faces
                * human_faces
            )

        return (
            -cubes_secured,
            -immediate_human_wins_blocked,
            -live_cubes_touched,
            -computer_progress,
            -human_pressure,
            decided_cubes_touched,
            face_key,
        )

    return min(
        available_faces,
        key=move_rank,
    )


class DotsAndBoxes3DApp(
    Stage4DotsAndBoxes3DApp
):
    """
    Stage 5B interface.

    The Stage 4 application is retained as the base class so its tested
    projection, camera, grid and utility functions remain available.
    """

    VERTEX_PICK_DISTANCE = 14.0
    CLICK_DRAG_THRESHOLD = 5.0
    COMPUTER_DELAY_MS = 450

    HUMAN_FACE_COLOUR = "#1787B8"
    COMPUTER_FACE_COLOUR = "#C84D64"

    PREVIEW_FACE_COLOUR = "#F5A623"
    PREVIEW_FACE_OUTLINE = "#FFD27A"

    FIRST_VERTEX_COLOUR = "#FFFFFF"
    SECOND_VERTEX_COLOUR = "#FFB020"
    VALID_VERTEX_COLOUR = "#75E6A4"
    HOVER_VERTEX_COLOUR = "#FFE66D"
    NORMAL_VERTEX_COLOUR = "#D9E2EC"

    # Stage 7A guided-vertex colours.
    FIRST_OPTION_FILL = "#162533"
    FIRST_OPTION_OUTLINE = "#63D8FF"

    INVALID_VERTEX_FILL = "#283746"
    INVALID_VERTEX_OUTLINE = "#35485A"

    VALID_SECOND_FILL = "#63E69A"
    VALID_SECOND_OUTLINE = "#D2FFE3"

    SELECTED_FIRST_FILL = "#FFFFFF"
    SELECTED_FIRST_OUTLINE = "#F5A623"

    SELECTED_SECOND_FILL = "#FFB020"
    SELECTED_SECOND_OUTLINE = "#FFE0A0"

    HOVER_FIRST_FILL = "#FFE66D"
    HOVER_FIRST_OUTLINE = "#FFF4B0"

    HOVER_SECOND_FILL = "#FFE66D"
    HOVER_SECOND_OUTLINE = "#63E69A"

    FIRST_OPTION_RADIUS = 6
    INVALID_VERTEX_RADIUS = 3
    VALID_SECOND_RADIUS = 8
    SELECTED_VERTEX_RADIUS = 10
    HOVER_VERTEX_RADIUS = 10

    # --------------------------------------------------------------
    # Stage 8B cube-status badge appearance
    # --------------------------------------------------------------

    CUBE_BADGE_BACKGROUND = "#111A27"

    CUBE_BADGE_HUMAN_TEXT = "#35C2FF"
    CUBE_BADGE_COMPUTER_TEXT = "#FF7085"
    CUBE_BADGE_UNCLAIMED_TEXT = "#D2DCE6"

    CUBE_BADGE_VALUE_TEXT = "#D2DCE6"
    CUBE_BADGE_PREVIEW_TEXT = "#C6FF91"

    CUBE_BADGE_OPEN_BORDER = "#52677D"
    CUBE_BADGE_CONTESTED_BORDER = "#FFB020"
    CUBE_BADGE_TIED_BORDER = "#AAB4BF"

    CUBE_BADGE_HUMAN_BORDER = "#35C2FF"
    CUBE_BADGE_COMPUTER_BORDER = "#FF7085"

    # Brighter than the Y-axis lines, making scoring previews clearer.
    CUBE_BADGE_PREVIEW_BORDER = "#B8FF5A"

    # Slightly smaller than the original 39 × 20 half-size.
    CUBE_BADGE_HALF_WIDTH = 34
    CUBE_BADGE_HALF_HEIGHT = 18

    CUBE_BADGE_FONT = (
        "Consolas",
        8,
        "bold",
    )

    CUBE_BADGE_VALUE_FONT = (
        "Consolas",
        7,
    )

    CUBE_HOVER_EDGE_COLOUR = "#FFF19A"
    CUBE_HOVER_EDGE_OUTLINE = "#6A5B20"
    


    # --------------------------------------------------------------
    # Stage 8C responsive layout
    # --------------------------------------------------------------

    DEFAULT_WINDOW_WIDTH = 1500
    DEFAULT_WINDOW_HEIGHT = 900

    MINIMUM_WINDOW_WIDTH = 1000
    MINIMUM_WINDOW_HEIGHT = 700

    SIDE_PANEL_WIDTH = 340

    SIDE_PANEL_SCROLL_STEP = 4

    QUICK_BOARD_ZOOM = 168.0
    STANDARD_BOARD_ZOOM = 112.0
    LARGE_BOARD_ZOOM = 82.0



    # --------------------------------------------------------------
    # Stage 8D board-size selection
    # --------------------------------------------------------------

    QUICK_BOARD_SIZE = (
        2,
        2,
        2,
    )

    STANDARD_BOARD_SIZE = (
        3,
        3,
        3,
    )

    BOARD_SIZE_BUTTON_COLOUR = "#2B394C"
    BOARD_SIZE_ACTIVE_COLOUR = "#2E7DAD"
    BOARD_SIZE_HOVER_COLOUR = "#36506A"


    def _initial_zoom_for_board(
        self,
    ) -> float:
        """
        Return an appropriate initial zoom for the current board size.

        A 2 × 2 × 2 board can occupy more of the Canvas. The eventual
        3 × 3 × 3 board needs a smaller initial zoom because it contains
        four rather than three lattice vertices along each axis.
        """
        largest_dimension = max(
            self.board.x_cells,
            self.board.y_cells,
            self.board.z_cells,
        )

        if largest_dimension <= 2:
            return self.QUICK_BOARD_ZOOM

        if largest_dimension == 3:
            return self.STANDARD_BOARD_ZOOM

        return self.LARGE_BOARD_ZOOM
    
    def __init__(
        self,
        root: tk.Tk,
        board: Lattice3D,
    ) -> None:
        """
        Initialise the active Stage 8C application.

        The obsolete edge-game base constructor is not called. Every
        active model, camera, selection and interface state variable is
        therefore initialised here.
        """
        self.root = root
        self.board = board

        self.camera = Camera3D()

        self.camera.set_zoom(
            self._initial_zoom_for_board()
        )

        self.projected_points: Dict[
            Point3D,
            ProjectedPoint,
        ] = {}

        self.redraw_after_id: Optional[
            str
        ] = None

        self.computer_after_id: Optional[
            str
        ] = None

        # --------------------------------------------------------------
        # Camera state
        # --------------------------------------------------------------

        self.drag_mode: Optional[
            str
        ] = None

        self.last_mouse_position: Optional[
            Tuple[int, int]
        ] = None

        self.left_press_position: Optional[
            Tuple[int, int]
        ] = None

        self.mouse_position: Optional[
            Tuple[int, int]
        ] = None

        self.view_description = (
            "Free view"
        )

        # --------------------------------------------------------------
        # Vertex-selection state
        # --------------------------------------------------------------

        self.hovered_vertex: Optional[
            Point3D
        ] = None

        self.vertex_candidates: List[
            VertexCandidate
        ] = []

        self.vertex_candidate_index = 0

        self.first_vertex: Optional[
            Point3D
        ] = None

        self.second_vertex: Optional[
            Point3D
        ] = None

        self.valid_second_vertices: Set[
            Point3D
        ] = set()

        self.pending_face_key: Optional[
            FaceKey
        ] = None

        # --------------------------------------------------------------
        # Turn and game state
        # --------------------------------------------------------------

        self.current_player: Optional[
            str
        ] = "human"

        self.last_move_result: Optional[
            MoveResult
        ] = None

        self.game_ended = False

        self.turn_message = (
            "Your turn. Select the first "
            "corner of an unclaimed face."
        )

        # --------------------------------------------------------------
        # Cube-badge state
        # --------------------------------------------------------------

        self.show_cube_badges = True

        self.hovered_cube_key: Optional[
            CubeKey
        ] = None

        # --------------------------------------------------------------
        # Scrollable-panel state
        # --------------------------------------------------------------

        self.side_panel_window_id: Optional[
            int
        ] = None

        self._configure_window()
        self._build_interface()
        self._bind_events()

        self.root.after(
            20,
            self.redraw,
        )

    def _build_game_buttons(
        self,
    ) -> None:
        """
        Build the Stage 8D game-management button rows.

        The first row starts a new Quick or Standard game directly.
        The second row ends the current game without closing the window.
        """
        tk.Label(
            self.side_panel,
            text="NEW GAME",
            font=(
                "Segoe UI",
                11,
                "bold",
            ),
            fg=self.PREVIEW_FACE_COLOUR,
            bg=self.PANEL_COLOUR,
        ).pack(
            anchor="w",
            padx=20,
            pady=(10, 4),
        )

        new_game_row = tk.Frame(
            self.side_panel,
            bg=self.PANEL_COLOUR,
        )
        new_game_row.pack(
            fill=tk.X,
            padx=16,
            pady=(2, 0),
        )

        self.new_quick_game_button = tk.Button(
            new_game_row,
            text="New 2 × 2",
            command=self.start_quick_game,
            font=(
                "Segoe UI",
                9,
                "bold",
            ),
            fg="#FFFFFF",
            bg="#2E6FB7",
            activebackground="#3A83D1",
            activeforeground="#FFFFFF",
            relief=tk.FLAT,
            bd=0,
            width=12,
            cursor="hand2",
            takefocus=True,
        )
        self.new_quick_game_button.pack(
            side=tk.LEFT,
            padx=3,
        )

        self.new_standard_game_button = tk.Button(
            new_game_row,
            text="New 3 × 3",
            command=self.start_standard_game,
            font=(
                "Segoe UI",
                9,
                "bold",
            ),
            fg="#FFFFFF",
            bg="#6B59B5",
            activebackground="#806CCF",
            activeforeground="#FFFFFF",
            relief=tk.FLAT,
            bd=0,
            width=12,
            cursor="hand2",
            takefocus=True,
        )
        self.new_standard_game_button.pack(
            side=tk.LEFT,
            padx=3,
        )

        management_row = tk.Frame(
            self.side_panel,
            bg=self.PANEL_COLOUR,
        )
        management_row.pack(
            fill=tk.X,
            padx=16,
            pady=(7, 0),
        )

        tk.Button(
            management_row,
            text="End current game",
            command=self.end_game,
            font=(
                "Segoe UI",
                9,
                "bold",
            ),
            fg="#FFFFFF",
            bg="#8E3D4B",
            activebackground="#A94A5A",
            activeforeground="#FFFFFF",
            relief=tk.FLAT,
            bd=0,
            width=27,
            cursor="hand2",
            takefocus=True,
        ).pack(
            side=tk.LEFT,
            padx=3,
        )

        tk.Label(
            self.side_panel,
            text=(
                "Starting either board size clears the "
                "current position and scores."
            ),
            justify=tk.LEFT,
            wraplength=275,
            font=(
                "Segoe UI",
                8,
            ),
            fg=self.MUTED_TEXT_COLOUR,
            bg=self.PANEL_COLOUR,
        ).pack(
            anchor="w",
            padx=20,
            pady=(6, 0),
        )

    def _board_size_name(
        self,
        dimensions: Optional[
            Tuple[int, int, int]
        ] = None,
    ) -> str:
        """
        Return a readable name for the supplied board dimensions.

        If dimensions are omitted, use the active board.
        """
        if dimensions is None:
            dimensions = (
                self.board.x_cells,
                self.board.y_cells,
                self.board.z_cells,
            )

        if dimensions == self.QUICK_BOARD_SIZE:
            return "Quick game"

        if dimensions == self.STANDARD_BOARD_SIZE:
            return "Standard game"

        return "Custom game"



    def _current_board_dimensions(
        self,
    ) -> Tuple[int, int, int]:
        """
        Return the active board dimensions.
        """
        return (
            self.board.x_cells,
            self.board.y_cells,
            self.board.z_cells,
        )

    def _default_badge_visibility_for_board(
        self,
        dimensions: Tuple[
            int,
            int,
            int,
        ],
    ) -> bool:
        """
        Return the default cube-badge visibility for a board size.

        Eight badges are practical on the 2 × 2 × 2 board. Twenty-seven
        permanent badges are too dense on the 3 × 3 × 3 board, so labels
        begin hidden there and can be displayed using C.
        """
        return (
            dimensions
            == self.QUICK_BOARD_SIZE
        )


    def change_board_size(
        self,
        dimensions: Tuple[
            int,
            int,
            int,
        ],
    ) -> None:
        """
        Start a completely fresh game using the requested dimensions.

        Supported sizes:
        - 2 x 2 x 2 Quick game
        - 3 x 3 x 3 Standard game

        Selecting the current dimensions restarts that board. Active
        scoring rules are preserved.
        """
        supported_sizes = {
            self.QUICK_BOARD_SIZE,
            self.STANDARD_BOARD_SIZE,
        }

        if dimensions not in supported_sizes:
            raise ValueError(
                "Supported game boards are "
                "2 x 2 x 2 and 3 x 3 x 3."
            )

        self._cancel_pending_callbacks()

        active_scoring_rules = (
            self.board.scoring_rules
        )

        self.board = Lattice3D(
            x_cells=dimensions[0],
            y_cells=dimensions[1],
            z_cells=dimensions[2],
            scoring_rules=(
                active_scoring_rules
            ),
        )

        self._reset_interface_state_for_new_board()

        self.show_cube_badges = (
            self._default_badge_visibility_for_board(
                dimensions
            )
        )

        self.camera.reset()

        self.camera.set_zoom(
            self._initial_zoom_for_board()
        )

        board_name = (
            self._board_size_name(
                dimensions
            )
        )

        badge_message = (
            "Cube labels are shown."
            if self.show_cube_badges
            else (
                "Cube labels are hidden. "
                "Press C to show them."
            )
        )

        self.turn_message = (
            f"New {board_name.lower()} started. "
            f"{badge_message} "
            "Select the first corner "
            "of an unclaimed face."
        )

        self._update_board_size_controls()
        self._update_new_game_buttons()

        if hasattr(
            self,
            "side_canvas",
        ):
            self.side_canvas.yview_moveto(
                0.0
            )

        self._request_redraw()


    def start_quick_game(
        self,
    ) -> None:
        """
        Start or restart a Quick 2 x 2 x 2 game.
        """
        self.change_board_size(
            self.QUICK_BOARD_SIZE
        )

    def start_standard_game(
        self,
    ) -> None:
        """
        Start or restart a Standard 3 x 3 x 3 game.
        """
        self.change_board_size(
            self.STANDARD_BOARD_SIZE
        )

    def _on_quick_game_key(
        self,
        event: tk.Event,
    ) -> str:
        """
        Start a 2 × 2 × 2 game using the 2 key.
        """
        self.start_quick_game()
        return "break"

    def _on_standard_game_key(
        self,
        event: tk.Event,
    ) -> str:
        """
        Start a 3 × 3 × 3 game using the 3 key.
        """
        self.start_standard_game()
        return "break"





    def _reset_interface_state_for_new_board(
        self,
    ) -> None:
        """
        Clear all temporary interaction state after changing the board.
        """
        self.drag_mode = None
        self.last_mouse_position = None
        self.left_press_position = None
        self.mouse_position = None

        self.hovered_vertex = None
        self.vertex_candidates = []
        self.vertex_candidate_index = 0

        self.first_vertex = None
        self.second_vertex = None
        self.valid_second_vertices = set()
        self.pending_face_key = None

        self.hovered_cube_key = None

        self.current_player = "human"
        self.last_move_result = None
        self.game_ended = False

        self.view_description = (
            "Free view"
        )

    def _cancel_pending_callbacks(
        self,
    ) -> None:
        """
        Cancel pending redraw and computer-turn callbacks.
        """
        if (
            self.computer_after_id
            is not None
        ):
            try:
                self.root.after_cancel(
                    self.computer_after_id
                )
            except tk.TclError:
                pass

            self.computer_after_id = None

        if (
            self.redraw_after_id
            is not None
        ):
            try:
                self.root.after_cancel(
                    self.redraw_after_id
                )
            except tk.TclError:
                pass

            self.redraw_after_id = None



    def _update_board_size_controls(
        self,
    ) -> None:
        """
        Update the board description and active button colours.
        """
        if not hasattr(
            self,
            "board_size_status_label",
        ):
            return

        dimensions = (
            self._current_board_dimensions()
        )

        board_name = (
            self._board_size_name(
                dimensions
            )
        )

        badge_status = (
            "shown"
            if self.show_cube_badges
            else "hidden"
        )

        self.board_size_status_label.config(
            text=(
                f"{board_name}\n"
                f"{self._board_description(dimensions)}\n"
                f"Cube labels initially "
                f"{badge_status}"
            )
        )

        quick_is_active = (
            dimensions
            == self.QUICK_BOARD_SIZE
        )

        standard_is_active = (
            dimensions
            == self.STANDARD_BOARD_SIZE
        )

        self.quick_board_button.config(
            bg=(
                self.BOARD_SIZE_ACTIVE_COLOUR
                if quick_is_active
                else self.BOARD_SIZE_BUTTON_COLOUR
            ),
            state=(
                tk.DISABLED
                if quick_is_active
                else tk.NORMAL
            ),
        )

        self.standard_board_button.config(
            bg=(
                self.BOARD_SIZE_ACTIVE_COLOUR
                if standard_is_active
                else self.BOARD_SIZE_BUTTON_COLOUR
            ),
            state=(
                tk.DISABLED
                if standard_is_active
                else tk.NORMAL
            ),
        )



    def _build_board_size_controls(
        self,
    ) -> None:
        """
        Build the Quick and Standard board-size controls.
        """
        tk.Label(
            self.side_panel,
            text="BOARD SIZE",
            font=(
                "Segoe UI",
                11,
                "bold",
            ),
            fg=self.PREVIEW_FACE_COLOUR,
            bg=self.PANEL_COLOUR,
        ).pack(
            anchor="w",
            padx=20,
            pady=(12, 4),
        )

        self.board_size_status_label = (
            tk.Label(
                self.side_panel,
                text="",
                justify=tk.LEFT,
                anchor="w",
                wraplength=275,
                font=(
                    "Consolas",
                    8,
                ),
                fg=self.TEXT_COLOUR,
                bg=self.PANEL_COLOUR,
            )
        )
        self.board_size_status_label.pack(
            anchor="w",
            fill=tk.X,
            padx=20,
            pady=(0, 7),
        )

        button_row = tk.Frame(
            self.side_panel,
            bg=self.PANEL_COLOUR,
        )
        button_row.pack(
            fill=tk.X,
            padx=16,
            pady=(0, 4),
        )

        self.quick_board_button = (
            tk.Button(
                button_row,
                text="2 × 2 × 2",
                command=(
                    self.start_quick_game
                ),
                font=(
                    "Segoe UI",
                    9,
                    "bold",
                ),
                fg="#FFFFFF",
                bg=(
                    self.BOARD_SIZE_BUTTON_COLOUR
                ),
                activebackground=(
                    self.BOARD_SIZE_HOVER_COLOUR
                ),
                activeforeground="#FFFFFF",
                relief=tk.FLAT,
                bd=0,
                width=10,
                cursor="hand2",
                takefocus=True,
            )
        )
        self.quick_board_button.pack(
            side=tk.LEFT,
            padx=3,
        )

        self.standard_board_button = (
            tk.Button(
                button_row,
                text="3 × 3 × 3",
                command=(
                    self.start_standard_game
                ),
                font=(
                    "Segoe UI",
                    9,
                    "bold",
                ),
                fg="#FFFFFF",
                bg=(
                    self.BOARD_SIZE_BUTTON_COLOUR
                ),
                activebackground=(
                    self.BOARD_SIZE_HOVER_COLOUR
                ),
                activeforeground="#FFFFFF",
                relief=tk.FLAT,
                bd=0,
                width=10,
                cursor="hand2",
                takefocus=True,
            )
        )
        self.standard_board_button.pack(
            side=tk.LEFT,
            padx=3,
        )

        tk.Label(
            self.side_panel,
            text=(
                "2 = Quick game\n"
                "3 = Standard game"
            ),
            justify=tk.LEFT,
            font=(
                "Consolas",
                8,
            ),
            fg=self.MUTED_TEXT_COLOUR,
            bg=self.PANEL_COLOUR,
        ).pack(
            anchor="w",
            padx=20,
            pady=(2, 0),
        )

        self._update_board_size_controls()



    def _board_description(
        self,
        dimensions: Optional[
            Tuple[int, int, int]
        ] = None,
    ) -> str:
        """
        Return a concise description of a supported board size.
        """
        if dimensions is None:
            dimensions = (
                self._current_board_dimensions()
            )

        x_cells, y_cells, z_cells = (
            dimensions
        )

        point_count = (
            (x_cells + 1)
            * (y_cells + 1)
            * (z_cells + 1)
        )

        cube_count = (
            x_cells
            * y_cells
            * z_cells
        )

        face_count = (
            x_cells
            * y_cells
            * (z_cells + 1)
            + x_cells
            * (y_cells + 1)
            * z_cells
            + (x_cells + 1)
            * y_cells
            * z_cells
        )

        return (
            f"{x_cells} × "
            f"{y_cells} × "
            f"{z_cells}\n"
            f"{cube_count} cubes  •  "
            f"{face_count} faces  •  "
            f"{point_count} vertices"
        )




    def _on_cube_badge_enter(
        self,
        event: tk.Event,
        cube_key: CubeKey,
    ) -> str:
        """
        Highlight the badge's cube and suspend vertex hover beneath the
        opaque badge.
        """
        self.hovered_cube_key = (
            cube_key
        )

        self.hovered_vertex = None
        self.vertex_candidates = []
        self.vertex_candidate_index = 0

        status = (
            self.board
            .cube_display_status(
                cube_key
            )
        )

        self.turn_message = (
            f"Cube {cube_key}: "
            f"Human {status.human_faces}, "
            f"Computer {status.computer_faces}, "
            f"Unclaimed {status.unclaimed_faces}."
        )

        self._request_redraw()

        return "break"



    def _on_cube_badge_leave(
        self,
        event: tk.Event,
    ) -> str:
        """
        Remove the badge-hover cube highlight.
        """
        self.hovered_cube_key = None

        if (
            not self.game_ended
            and self.current_player
            == "human"
        ):
            self.turn_message = (
                "Your turn. Select two "
                "opposite face corners."
            )

        self._request_redraw()

        return "break"



    def _cube_edge_keys(
        self,
        cube_key: CubeKey,
    ) -> List[EdgeKey]:
        """
        Return the twelve lattice edges belonging to one unit cube.
        """
        cube = self.board.cubes[
            cube_key
        ]

        corner_set = set(
            cube.corner_points
        )

        return [
            edge_key
            for edge_key
            in self.board.edges
            if (
                edge_key[0]
                in corner_set
                and edge_key[1]
                in corner_set
            )
        ]



    def _draw_hovered_cube_outline(
        self,
    ) -> None:
        """
        Draw a bright overlay around the cube whose badge is hovered.
        """
        if self.hovered_cube_key is None:
            return

        if (
            self.hovered_cube_key
            not in self.board.cubes
        ):
            return

        for edge_key in self._cube_edge_keys(
            self.hovered_cube_key
        ):
            edge = self.board.edges[
                edge_key
            ]

            point_a = (
                self.projected_points[
                    edge.point_a
                ]
            )

            point_b = (
                self.projected_points[
                    edge.point_b
                ]
            )

            # Dark underlay separates the highlight from the existing
            # coloured wireframe.
            self.canvas.create_line(
                point_a.screen_x,
                point_a.screen_y,
                point_b.screen_x,
                point_b.screen_y,
                fill=(
                    self.CUBE_HOVER_EDGE_OUTLINE
                ),
                width=10,
                capstyle=tk.ROUND,
                tags=(
                    "hovered_cube_outline",
                ),
            )

            self.canvas.create_line(
                point_a.screen_x,
                point_a.screen_y,
                point_b.screen_x,
                point_b.screen_y,
                fill=(
                    self.CUBE_HOVER_EDGE_COLOUR
                ),
                width=4,
                capstyle=tk.ROUND,
                tags=(
                    "hovered_cube_outline",
                ),
            )




    def _on_toggle_cube_badges(
        self,
        event: tk.Event,
    ) -> str:
        """
        Toggle all cube-centre status badges.
        """
        self.show_cube_badges = (
            not self.show_cube_badges
        )

        visibility = (
            "shown"
            if self.show_cube_badges
            else "hidden"
        )

        self.turn_message = (
            f"Cube status badges {visibility}."
        )

        self._request_redraw()

        return "break"

    def _project_cube_centre(
        self,
        cube_key: CubeKey,
    ) -> ProjectedPoint:
        """
        Project the centre of one unit cube onto the Canvas.
        """
        centre = self.board.cube_centre(
            cube_key
        )

        width = max(
            self.canvas.winfo_width(),
            self.MIN_CANVAS_WIDTH,
        )

        height = max(
            self.canvas.winfo_height(),
            self.MIN_CANVAS_HEIGHT,
        )

        dimensions = (
            self.board.x_cells,
            self.board.y_cells,
            self.board.z_cells,
        )

        return self.camera.project(
            point=centre,
            board_dimensions=dimensions,
            canvas_width=width,
            canvas_height=height,
        )

    def _current_preview_face(
        self,
    ) -> Optional[FaceKey]:
        """
        Return the confirmed or hovered face currently being previewed.
        """
        if self.pending_face_key is not None:
            return self.pending_face_key

        if (
            self.first_vertex is None
            or self.hovered_vertex is None
            or self.hovered_vertex
            not in self.valid_second_vertices
        ):
            return None

        try:
            return (
                self.board
                .face_key_from_opposite_vertices(
                    self.first_vertex,
                    self.hovered_vertex,
                )
            )

        except ValueError:
            return None

    def _cube_badge_border_colour(
        self,
        status: CubeDisplayStatus,
    ) -> str:
        """
        Return the badge border colour for the cube's current state.
        """
        if status.preview_points > 0:
            return (
                self.CUBE_BADGE_PREVIEW_BORDER
            )

        if status.is_tied:
            return (
                self.CUBE_BADGE_TIED_BORDER
            )

        if status.owner == "human":
            return (
                self.CUBE_BADGE_HUMAN_BORDER
            )

        if status.owner == "computer":
            return (
                self.CUBE_BADGE_COMPUTER_BORDER
            )

        if status.is_contested:
            return (
                self.CUBE_BADGE_CONTESTED_BORDER
            )

        return (
            self.CUBE_BADGE_OPEN_BORDER
        )

    def _draw_single_cube_badge(
        self,
        cube_key: CubeKey,
        projected: ProjectedPoint,
        status: CubeDisplayStatus,
    ) -> None:
        """
        Draw one compact colour-separated cube badge.
        """
        centre_x = (
            projected.screen_x
        )

        centre_y = (
            projected.screen_y
        )

        scale = max(
            0.82,
            min(
                1.15,
                1.0
                - projected.depth
                * 0.045,
            ),
        )

        half_width = (
            self.CUBE_BADGE_HALF_WIDTH
            * scale
        )

        half_height = (
            self.CUBE_BADGE_HALF_HEIGHT
            * scale
        )

        border_colour = (
            self._cube_badge_border_colour(
                status
            )
        )

        border_width = (
            4
            if status.preview_points > 0
            else 3
        )

        badge_tag = (
            "cube_badge_"
            f"{cube_key[0]}_"
            f"{cube_key[1]}_"
            f"{cube_key[2]}"
        )

        tags = (
            "cube_badge",
            badge_tag,
        )

        self.canvas.create_rectangle(
            centre_x - half_width,
            centre_y - half_height,
            centre_x + half_width,
            centre_y + half_height,
            fill=(
                self.CUBE_BADGE_BACKGROUND
            ),
            outline=border_colour,
            width=border_width,
            tags=tags,
        )

        # ----------------------------------------------------------
        # Colour-separated H/C/U values
        # ----------------------------------------------------------

        count_y = (
            centre_y - 6 * scale
        )

        horizontal_offset = (
            21 * scale
        )

        self.canvas.create_text(
            centre_x - horizontal_offset,
            count_y,
            text=(
                f"H{status.human_faces}"
            ),
            font=self.CUBE_BADGE_FONT,
            fill=(
                self.CUBE_BADGE_HUMAN_TEXT
            ),
            anchor="center",
            tags=tags,
        )

        self.canvas.create_text(
            centre_x,
            count_y,
            text=(
                f"C{status.computer_faces}"
            ),
            font=self.CUBE_BADGE_FONT,
            fill=(
                self.CUBE_BADGE_COMPUTER_TEXT
            ),
            anchor="center",
            tags=tags,
        )

        self.canvas.create_text(
            centre_x + horizontal_offset,
            count_y,
            text=(
                f"U{status.unclaimed_faces}"
            ),
            font=self.CUBE_BADGE_FONT,
            fill=(
                self.CUBE_BADGE_UNCLAIMED_TEXT
            ),
            anchor="center",
            tags=tags,
        )

        # ----------------------------------------------------------
        # Current point values and preview increase
        # ----------------------------------------------------------

        value_text = (
            f"{status.human_value}pt"
            " | "
            f"{status.computer_value}pt"
        )

        value_colour = (
            self.CUBE_BADGE_VALUE_TEXT
        )

        if status.preview_points > 0:
            value_text += (
                f"  +{status.preview_points}"
            )

            value_colour = (
                self.CUBE_BADGE_PREVIEW_TEXT
            )

        self.canvas.create_text(
            centre_x,
            centre_y + 7 * scale,
            text=value_text,
            font=(
                self.CUBE_BADGE_VALUE_FONT
            ),
            fill=value_colour,
            anchor="center",
            tags=tags,
        )

        # Show cube coordinates only on the actively hovered badge.
        if (
            self.hovered_cube_key
            == cube_key
        ):
            self.canvas.create_text(
                centre_x,
                centre_y
                - half_height
                - 10,
                text=(
                    f"Cube {cube_key}"
                ),
                font=(
                    "Consolas",
                    7,
                    "bold",
                ),
                fill=(
                    self.CUBE_HOVER_EDGE_COLOUR
                ),
                anchor="center",
                tags=tags,
            )

        # ----------------------------------------------------------
        # Badge hover bindings
        # ----------------------------------------------------------

        self.canvas.tag_bind(
            badge_tag,
            "<Enter>",
            lambda event, key=cube_key: (
                self._on_cube_badge_enter(
                    event,
                    key,
                )
            ),
        )

        self.canvas.tag_bind(
            badge_tag,
            "<Leave>",
            self._on_cube_badge_leave,
        )


    def _draw_cube_badges(
        self,
    ) -> None:
        """
        Draw depth-sorted cube status badges.

        Hovering over a badge highlights that badge's cube.
        """
        if not self.show_cube_badges:
            self.hovered_cube_key = None
            return

        preview_face_key = (
            self._current_preview_face()
        )

        preview_player = (
            "human"
            if (
                preview_face_key
                is not None
                and not self.game_ended
                and self.current_player
                == "human"
            )
            else None
        )

        badge_items = []

        for cube_key in self.board.cubes:
            projected = (
                self._project_cube_centre(
                    cube_key
                )
            )

            status = (
                self.board
                .cube_display_status(
                    cube_key=cube_key,
                    preview_face_key=(
                        preview_face_key
                    ),
                    preview_player=(
                        preview_player
                    ),
                )
            )

            badge_items.append(
                (
                    projected.depth,
                    cube_key,
                    projected,
                    status,
                )
            )

        badge_items.sort(
            key=lambda item: (
                item[0],
                item[1],
            ),
            reverse=True,
        )

        for (
            _,
            cube_key,
            projected,
            status,
        ) in badge_items:
            self._draw_single_cube_badge(
                cube_key=cube_key,
                projected=projected,
                status=status,
            )

    def _configure_window(
        self,
    ) -> None:
        """
        Configure the Stage 8C application window.
        """
        self.root.title(
            "3D Dots and Boxes - Stage 8C"
        )

        screen_width = (
            self.root.winfo_screenwidth()
        )

        screen_height = (
            self.root.winfo_screenheight()
        )

        window_width = min(
            self.DEFAULT_WINDOW_WIDTH,
            max(
                self.MINIMUM_WINDOW_WIDTH,
                screen_width - 80,
            ),
        )

        window_height = min(
            self.DEFAULT_WINDOW_HEIGHT,
            max(
                self.MINIMUM_WINDOW_HEIGHT,
                screen_height - 100,
            ),
        )

        self.root.geometry(
            f"{window_width}x{window_height}"
        )

        self.root.minsize(
            self.MINIMUM_WINDOW_WIDTH,
            self.MINIMUM_WINDOW_HEIGHT,
        )

        self.root.configure(
            bg=self.BACKGROUND_COLOUR
        )

    def _build_interface(
        self,
    ) -> None:
        """
        Create the Stage 8C interface.

        The game Canvas remains fixed while the right-hand information
        panel can scroll vertically when the window is not tall enough
        to display all controls.
        """
        self.main_frame = tk.Frame(
            self.root,
            bg=self.BACKGROUND_COLOUR,
        )
        self.main_frame.pack(
            fill=tk.BOTH,
            expand=True,
        )

        # --------------------------------------------------------------
        # Header
        # --------------------------------------------------------------

        self.header_frame = tk.Frame(
            self.main_frame,
            bg=self.PANEL_COLOUR,
            height=72,
        )
        self.header_frame.pack(
            fill=tk.X,
        )
        self.header_frame.pack_propagate(
            False
        )

        self.title_label = tk.Label(
            self.header_frame,
            text="3D DOTS AND BOXES",
            font=(
                "Segoe UI",
                18,
                "bold",
            ),
            fg=self.TITLE_COLOUR,
            bg=self.PANEL_COLOUR,
        )
        self.title_label.pack(
            side=tk.LEFT,
            padx=(22, 10),
            pady=16,
        )

        self.stage_label = tk.Label(
            self.header_frame,
            text=(
                "STAGE 8C  •  "
                "RESPONSIVE GAME LAYOUT"
            ),
            font=(
                "Segoe UI",
                10,
                "bold",
            ),
            fg=self.PREVIEW_FACE_COLOUR,
            bg=self.PANEL_COLOUR,
        )
        self.stage_label.pack(
            side=tk.LEFT,
            padx=8,
            pady=20,
        )

        # --------------------------------------------------------------
        # Main content area
        # --------------------------------------------------------------

        self.content_frame = tk.Frame(
            self.main_frame,
            bg=self.BACKGROUND_COLOUR,
        )
        self.content_frame.pack(
            fill=tk.BOTH,
            expand=True,
        )

        self.canvas = tk.Canvas(
            self.content_frame,
            bg=self.BACKGROUND_COLOUR,
            highlightthickness=0,
            bd=0,
            cursor="crosshair",
            takefocus=True,
        )
        self.canvas.pack(
            side=tk.LEFT,
            fill=tk.BOTH,
            expand=True,
        )

        # --------------------------------------------------------------
        # Scrollable side-panel container
        # --------------------------------------------------------------

        self.side_container = tk.Frame(
            self.content_frame,
            bg=self.PANEL_COLOUR,
            width=self.SIDE_PANEL_WIDTH,
        )
        self.side_container.pack(
            side=tk.RIGHT,
            fill=tk.Y,
        )
        self.side_container.pack_propagate(
            False
        )

        self.side_scrollbar = tk.Scrollbar(
            self.side_container,
            orient=tk.VERTICAL,
        )
        self.side_scrollbar.pack(
            side=tk.RIGHT,
            fill=tk.Y,
        )

        self.side_canvas = tk.Canvas(
            self.side_container,
            bg=self.PANEL_COLOUR,
            highlightthickness=0,
            bd=0,
            width=(
                self.SIDE_PANEL_WIDTH - 18
            ),
            yscrollcommand=(
                self.side_scrollbar.set
            ),
        )
        self.side_canvas.pack(
            side=tk.LEFT,
            fill=tk.BOTH,
            expand=True,
        )

        self.side_scrollbar.config(
            command=self.side_canvas.yview
        )

        self.side_panel = tk.Frame(
            self.side_canvas,
            bg=self.PANEL_COLOUR,
        )

        self.side_panel_window_id = (
            self.side_canvas.create_window(
                0,
                0,
                anchor="nw",
                window=self.side_panel,
            )
        )

        self.side_panel.bind(
            "<Configure>",
            self._on_side_panel_configure,
        )

        self.side_canvas.bind(
            "<Configure>",
            self._on_side_canvas_configure,
        )

        # Scroll only when the pointer is over the information panel.
        self.side_canvas.bind(
            "<Enter>",
            self._bind_side_panel_wheel,
        )

        self.side_canvas.bind(
            "<Leave>",
            self._unbind_side_panel_wheel,
        )

        self.side_panel.bind(
            "<Enter>",
            self._bind_side_panel_wheel,
        )

        self.side_panel.bind(
            "<Leave>",
            self._unbind_side_panel_wheel,
        )

        self._build_side_panel()


    def _on_side_panel_configure(
        self,
        event: tk.Event,
    ) -> None:
        """
        Update the side Canvas scroll region whenever its content size
        changes.
        """
        requested_width = max(
            self.side_panel.winfo_reqwidth(),
            self.side_canvas.winfo_width(),
        )

        requested_height = (
            self.side_panel.winfo_reqheight()
        )

        self.side_canvas.configure(
            scrollregion=(
                0,
                0,
                requested_width,
                requested_height,
            )
        )


    def _on_side_canvas_configure(
        self,
        event: tk.Event,
    ) -> None:
        """
        Keep the embedded side-panel frame the same width as the
        scrollable Canvas.
        """
        if (
            self.side_panel_window_id
            is None
        ):
            return

        self.side_canvas.itemconfigure(
            self.side_panel_window_id,
            width=event.width,
        )



    def _bind_side_panel_wheel(
        self,
        event: tk.Event,
    ) -> None:
        """
        Route wheel events to the side panel while the pointer is over
        it.
        """
        self.root.bind_all(
            "<MouseWheel>",
            self._on_side_panel_wheel,
        )

        self.root.bind_all(
            "<Button-4>",
            self._on_side_panel_wheel,
        )

        self.root.bind_all(
            "<Button-5>",
            self._on_side_panel_wheel,
        )


    def _unbind_side_panel_wheel(
        self,
        event: tk.Event,
    ) -> None:
        """
        Restore normal game-Canvas wheel behaviour when the pointer
        leaves the side panel.
        """
        self.root.unbind_all(
            "<MouseWheel>"
        )

        self.root.unbind_all(
            "<Button-4>"
        )

        self.root.unbind_all(
            "<Button-5>"
        )

        # Restore the game-Canvas bindings that control camera zoom.
        self.canvas.bind(
            "<MouseWheel>",
            self._on_mouse_wheel,
        )

        self.canvas.bind(
            "<Button-4>",
            self._on_mouse_wheel,
        )

        self.canvas.bind(
            "<Button-5>",
            self._on_mouse_wheel,
        )


    def _on_side_panel_wheel(
        self,
        event: tk.Event,
    ) -> str:
        """
        Scroll the side panel using Windows, macOS or Linux wheel events.
        """
        steps = (
            Camera3D
            .wheel_steps_from_values(
                delta=getattr(
                    event,
                    "delta",
                    0.0,
                ),
                button_number=getattr(
                    event,
                    "num",
                    None,
                ),
            )
        )

        if steps == 0:
            return "break"

        direction = (
            -1
            if steps > 0
            else 1
        )

        units = max(
            1,
            int(
                abs(steps)
                * self.SIDE_PANEL_SCROLL_STEP
            ),
        )

        self.side_canvas.yview_scroll(
            direction * units,
            "units",
        )

        return "break"

    def zoom_in(
        self,
    ) -> None:
        """
        Zoom the 3D board inward by one standard camera step.

        This provides a button-based alternative to the mouse wheel.
        """
        self.camera.zoom_by_steps(
            1.0
        )

        self._request_redraw()

    def zoom_out(
        self,
    ) -> None:
        """
        Zoom the 3D board outward by one standard camera step.

        This provides a button-based alternative to the mouse wheel.
        """
        self.camera.zoom_by_steps(
            -1.0
        )

        self._request_redraw()

    def _build_camera_buttons(
        self,
    ) -> None:
        """
        Build the Stage 8C camera-control row.

        Controls:
        - X, Y and Z select axis views.
        - Minus and plus adjust zoom.
        - Reset restores the free view and board-specific initial zoom.
        """
        button_frame = tk.Frame(
            self.side_panel,
            bg=self.PANEL_COLOUR,
        )
        button_frame.pack(
            fill=tk.X,
            padx=16,
            pady=(6, 0),
        )

        axis_buttons = (
            (
                "X",
                self.AXIS_X_COLOUR,
            ),
            (
                "Y",
                self.AXIS_Y_COLOUR,
            ),
            (
                "Z",
                self.AXIS_Z_COLOUR,
            ),
        )

        for axis, colour in axis_buttons:
            tk.Button(
                button_frame,
                text=axis,
                command=(
                    lambda selected_axis=axis:
                    self.snap_to_axis(
                        selected_axis
                    )
                ),
                font=(
                    "Segoe UI",
                    9,
                    "bold",
                ),
                fg="#FFFFFF",
                bg=colour,
                activebackground=colour,
                activeforeground="#FFFFFF",
                relief=tk.FLAT,
                bd=0,
                width=3,
                cursor="hand2",
                takefocus=True,
            ).pack(
                side=tk.LEFT,
                padx=3,
            )

        tk.Button(
            button_frame,
            text="-",
            command=self.zoom_out,
            font=(
                "Segoe UI",
                11,
                "bold",
            ),
            fg=self.TEXT_COLOUR,
            bg="#2B394C",
            activebackground="#36485F",
            activeforeground="#FFFFFF",
            relief=tk.FLAT,
            bd=0,
            width=3,
            cursor="hand2",
            takefocus=True,
        ).pack(
            side=tk.LEFT,
            padx=3,
        )

        tk.Button(
            button_frame,
            text="+",
            command=self.zoom_in,
            font=(
                "Segoe UI",
                11,
                "bold",
            ),
            fg=self.TEXT_COLOUR,
            bg="#2B394C",
            activebackground="#36485F",
            activeforeground="#FFFFFF",
            relief=tk.FLAT,
            bd=0,
            width=3,
            cursor="hand2",
            takefocus=True,
        ).pack(
            side=tk.LEFT,
            padx=3,
        )

        tk.Button(
            button_frame,
            text="Reset",
            command=self.reset_camera,
            font=(
                "Segoe UI",
                9,
                "bold",
            ),
            fg=self.TEXT_COLOUR,
            bg="#2B394C",
            activebackground="#36485F",
            activeforeground="#FFFFFF",
            relief=tk.FLAT,
            bd=0,
            width=6,
            cursor="hand2",
            takefocus=True,
        ).pack(
            side=tk.LEFT,
            padx=3,
        )

    def _update_new_game_buttons(
        self,
    ) -> None:
        """
        Update the explicit new-game buttons.

        The active board-size button is labelled Restart. Both buttons
        remain enabled, so the player can restart the active size or
        switch immediately to the other size.
        """
        if not hasattr(
            self,
            "new_quick_game_button",
        ):
            return

        if not hasattr(
            self,
            "new_standard_game_button",
        ):
            return

        dimensions = (
            self._current_board_dimensions()
        )

        quick_is_active = (
            dimensions
            == self.QUICK_BOARD_SIZE
        )

        standard_is_active = (
            dimensions
            == self.STANDARD_BOARD_SIZE
        )

        self.new_quick_game_button.config(
            text=(
                "Restart 2 × 2"
                if quick_is_active
                else "New 2 × 2"
            ),
            bg=(
                "#3A83D1"
                if quick_is_active
                else "#2E6FB7"
            ),
            activebackground="#3A83D1",
            state=tk.NORMAL,
        )

        self.new_standard_game_button.config(
            text=(
                "Restart 3 × 3"
                if standard_is_active
                else "New 3 × 3"
            ),
            bg=(
                "#806CCF"
                if standard_is_active
                else "#6B59B5"
            ),
            activebackground="#806CCF",
            state=tk.NORMAL,
        )            
            
    def _build_side_panel(
        self,
    ) -> None:
        """
        Build the complete Stage 8D side panel.

        The panel contains:
        - current game and score information;
        - board-size information and selectors;
        - camera information and controls;
        - face legend;
        - keyboard and mouse controls;
        - explicit New 2 x 2 and New 3 x 3 buttons;
        - an End current game button;
        - status messages.
        """
        # --------------------------------------------------------------
        # Game information
        # --------------------------------------------------------------

        tk.Label(
            self.side_panel,
            text="GAME",
            font=(
                "Segoe UI",
                11,
                "bold",
            ),
            fg=self.PREVIEW_FACE_COLOUR,
            bg=self.PANEL_COLOUR,
        ).pack(
            anchor="w",
            padx=20,
            pady=(16, 4),
        )

        self.turn_value_label = tk.Label(
            self.side_panel,
            text="",
            justify=tk.LEFT,
            anchor="w",
            font=(
                "Segoe UI",
                10,
                "bold",
            ),
            fg=self.TEXT_COLOUR,
            bg=self.PANEL_COLOUR,
        )
        self.turn_value_label.pack(
            anchor="w",
            fill=tk.X,
            padx=20,
        )

        self.score_value_label = tk.Label(
            self.side_panel,
            text="",
            justify=tk.LEFT,
            anchor="w",
            font=(
                "Consolas",
                9,
            ),
            fg=self.TEXT_COLOUR,
            bg=self.PANEL_COLOUR,
        )
        self.score_value_label.pack(
            anchor="w",
            fill=tk.X,
            padx=20,
            pady=(5, 0),
        )

        self.selection_value_label = tk.Label(
            self.side_panel,
            text="",
            justify=tk.LEFT,
            anchor="w",
            wraplength=275,
            font=(
                "Consolas",
                8,
            ),
            fg=self.MUTED_TEXT_COLOUR,
            bg=self.PANEL_COLOUR,
        )
        self.selection_value_label.pack(
            anchor="w",
            fill=tk.X,
            padx=20,
            pady=(8, 0),
        )

        move_button_row = tk.Frame(
            self.side_panel,
            bg=self.PANEL_COLOUR,
        )
        move_button_row.pack(
            fill=tk.X,
            padx=16,
            pady=(10, 0),
        )

        self.confirm_button = tk.Button(
            move_button_row,
            text="Claim face",
            command=self.confirm_pending_move,
            font=(
                "Segoe UI",
                9,
                "bold",
            ),
            fg="#FFFFFF",
            bg="#2E7D32",
            activebackground="#3D9A43",
            activeforeground="#FFFFFF",
            disabledforeground="#77818D",
            relief=tk.FLAT,
            bd=0,
            width=11,
            cursor="hand2",
            takefocus=True,
        )
        self.confirm_button.pack(
            side=tk.LEFT,
            padx=3,
        )

        self.cancel_button = tk.Button(
            move_button_row,
            text="Back",
            command=self.cancel_selection_step,
            font=(
                "Segoe UI",
                9,
                "bold",
            ),
            fg=self.TEXT_COLOUR,
            bg="#2B394C",
            activebackground="#36485F",
            activeforeground="#FFFFFF",
            disabledforeground="#77818D",
            relief=tk.FLAT,
            bd=0,
            width=8,
            cursor="hand2",
            takefocus=True,
        )
        self.cancel_button.pack(
            side=tk.LEFT,
            padx=3,
        )

        # --------------------------------------------------------------
        # Board-size information
        # --------------------------------------------------------------

        self._add_separator()

        self._build_board_size_controls()

        # --------------------------------------------------------------
        # Camera information and controls
        # --------------------------------------------------------------

        self._add_separator()

        tk.Label(
            self.side_panel,
            text="CAMERA",
            font=(
                "Segoe UI",
                11,
                "bold",
            ),
            fg=self.AXIS_Z_COLOUR,
            bg=self.PANEL_COLOUR,
        ).pack(
            anchor="w",
            padx=20,
            pady=(9, 3),
        )

        self.camera_value_label = tk.Label(
            self.side_panel,
            text="",
            justify=tk.LEFT,
            anchor="w",
            font=(
                "Consolas",
                8,
            ),
            fg=self.TEXT_COLOUR,
            bg=self.PANEL_COLOUR,
        )
        self.camera_value_label.pack(
            anchor="w",
            fill=tk.X,
            padx=20,
        )

        self._build_camera_buttons()

        # --------------------------------------------------------------
        # Face legend
        # --------------------------------------------------------------

        self._add_separator()

        tk.Label(
            self.side_panel,
            text="FACE LEGEND",
            font=(
                "Segoe UI",
                11,
                "bold",
            ),
            fg=self.AXIS_Z_COLOUR,
            bg=self.PANEL_COLOUR,
        ).pack(
            anchor="w",
            padx=20,
            pady=(9, 2),
        )

        self._add_legend_item(
            "Human face",
            self.HUMAN_FACE_COLOUR,
        )

        self._add_legend_item(
            "Computer face",
            self.COMPUTER_FACE_COLOUR,
        )

        self._add_legend_item(
            "Face preview",
            self.PREVIEW_FACE_COLOUR,
        )

        self._add_legend_item(
            "Valid second corner",
            self.VALID_VERTEX_COLOUR,
        )

        # --------------------------------------------------------------
        # Controls
        # --------------------------------------------------------------

        self._add_separator()

        tk.Label(
            self.side_panel,
            text="CONTROLS",
            font=(
                "Segoe UI",
                11,
                "bold",
            ),
            fg=self.AXIS_Z_COLOUR,
            bg=self.PANEL_COLOUR,
        ).pack(
            anchor="w",
            padx=20,
            pady=(9, 3),
        )

        tk.Label(
            self.side_panel,
            text=(
                "Click            select vertex\n"
                "Enter            claim face\n"
                "Backspace        step back\n"
                "Tab              cycle overlaps\n"
                "2                new 2 x 2 x 2 game\n"
                "3                new 3 x 3 x 3 game\n"
                "C                toggle cube labels\n"
                "Left-drag        rotate X / Y\n"
                "Right-drag       rotate Z\n"
                "Mouse wheel      zoom\n"
                "Esc              end current game"
            ),
            justify=tk.LEFT,
            anchor="w",
            font=(
                "Consolas",
                8,
            ),
            fg=self.MUTED_TEXT_COLOUR,
            bg=self.PANEL_COLOUR,
        ).pack(
            anchor="w",
            fill=tk.X,
            padx=20,
        )

        # --------------------------------------------------------------
        # Explicit game-management buttons
        # --------------------------------------------------------------

        self._add_separator()

        self._build_game_buttons()

        # --------------------------------------------------------------
        # Status message
        # --------------------------------------------------------------

        self.status_label = tk.Label(
            self.side_panel,
            text="",
            justify=tk.LEFT,
            anchor="w",
            wraplength=275,
            font=(
                "Segoe UI",
                9,
                "bold",
            ),
            fg=self.AXIS_Y_COLOUR,
            bg=self.PANEL_COLOUR,
        )
        self.status_label.pack(
            anchor="w",
            fill=tk.X,
            padx=20,
            pady=(12, 18),
        )

        self._update_camera_panel()
        self._update_game_panel()

    def _bind_events(
        self,
    ) -> None:
        """
        Bind the active Stage 8D mouse, camera, gameplay, badge and
        board-size controls.

        This is the only _bind_events() definition that should remain
        inside DotsAndBoxes3DApp.
        """
        # --------------------------------------------------------------
        # Canvas resize and pointer movement
        # --------------------------------------------------------------

        self.canvas.bind(
            "<Configure>",
            self._on_canvas_resize,
        )

        self.canvas.bind(
            "<Motion>",
            self._on_mouse_motion,
        )

        self.canvas.bind(
            "<Leave>",
            self._on_mouse_leave,
        )

        # --------------------------------------------------------------
        # Left-button click or X/Y rotation
        # --------------------------------------------------------------

        self.canvas.bind(
            "<ButtonPress-1>",
            self._on_left_press,
        )

        self.canvas.bind(
            "<B1-Motion>",
            self._on_left_drag,
        )

        self.canvas.bind(
            "<ButtonRelease-1>",
            self._on_left_release,
        )

        # --------------------------------------------------------------
        # Right-button Z-axis roll
        # --------------------------------------------------------------

        self.canvas.bind(
            "<ButtonPress-3>",
            self._on_right_press,
        )

        self.canvas.bind(
            "<B3-Motion>",
            self._on_right_drag,
        )

        self.canvas.bind(
            "<ButtonRelease-3>",
            self._on_drag_release,
        )

        # --------------------------------------------------------------
        # Mouse-wheel zoom
        # --------------------------------------------------------------

        self.canvas.bind(
            "<MouseWheel>",
            self._on_mouse_wheel,
        )

        self.canvas.bind(
            "<Button-4>",
            self._on_mouse_wheel,
        )

        self.canvas.bind(
            "<Button-5>",
            self._on_mouse_wheel,
        )

        # --------------------------------------------------------------
        # Camera keyboard shortcuts
        # --------------------------------------------------------------

        for key in (
            "r",
            "R",
        ):
            self.root.bind(
                f"<KeyPress-{key}>",
                self._on_reset_key,
            )

        for key in (
            "x",
            "X",
            "y",
            "Y",
            "z",
            "Z",
        ):
            self.root.bind(
                f"<KeyPress-{key}>",
                self._on_axis_key,
            )

        # --------------------------------------------------------------
        # Gameplay shortcuts
        # --------------------------------------------------------------

        self.root.bind(
            "<KeyPress-Tab>",
            self._on_cycle_vertex,
        )

        self.root.bind(
            "<Return>",
            self._on_confirm_key,
        )

        self.root.bind(
            "<KP_Enter>",
            self._on_confirm_key,
        )

        self.root.bind(
            "<BackSpace>",
            self._on_cancel_key,
        )

        self.root.bind(
            "<Escape>",
            self._on_end_game_key,
        )

        # --------------------------------------------------------------
        # Cube label shortcut
        # --------------------------------------------------------------

        self.root.bind(
            "<KeyPress-c>",
            self._on_toggle_cube_badges,
        )

        self.root.bind(
            "<KeyPress-C>",
            self._on_toggle_cube_badges,
        )

        # --------------------------------------------------------------
        # Stage 8D board-size shortcuts
        # --------------------------------------------------------------

        self.root.bind(
            "<KeyPress-2>",
            self._on_quick_game_key,
        )

        self.root.bind(
            "<KeyPress-3>",
            self._on_standard_game_key,
        )

        # Numeric keypad alternatives.
        self.root.bind(
            "<KP_2>",
            self._on_quick_game_key,
        )

        self.root.bind(
            "<KP_3>",
            self._on_standard_game_key,
        )

        self.canvas.focus_set()

    # --------------------------------------------------------------
    # Vertex discovery and picking
    # --------------------------------------------------------------

    def _selectable_vertices(
        self,
    ) -> Set[Point3D]:
        """
        Return the vertices that can legally be clicked at the current
        stage of the player's move.

        Before the first selection, a vertex is selectable if it belongs
        to at least one unclaimed face.

        After the first selection, only diagonally opposite vertices
        defining an unclaimed unit face are selectable.
        """
        if (
            self.game_ended
            or self.current_player != "human"
        ):
            return set()

        if self.first_vertex is not None:
            return set(
                self.valid_second_vertices
            )

        selectable: Set[
            Point3D
        ] = set()

        for face_key in (
            self.board.available_faces()
        ):
            selectable.update(
                face_key
            )

        return selectable

    def _valid_seconds_for(
        self,
        first_vertex: Point3D,
    ) -> Set[Point3D]:
        """
        Return every valid second vertex for the selected first vertex.

        A valid second vertex must:

        - be diagonally opposite the first vertex on a unit square;
        - resolve to a face in this lattice;
        - define a face that has not already been claimed.
        """
        valid_vertices: Set[
            Point3D
        ] = set()

        for face_key in (
            self.board.available_faces()
        ):
            if first_vertex not in face_key:
                continue

            for candidate in face_key:
                if candidate == first_vertex:
                    continue

                try:
                    resolved_face = (
                        self.board
                        .face_key_from_opposite_vertices(
                            first_vertex,
                            candidate,
                        )
                    )

                except ValueError:
                    continue

                if resolved_face == face_key:
                    valid_vertices.add(
                        candidate
                    )

        return valid_vertices

    def find_vertex_candidates(
        self,
        mouse_x: float,
        mouse_y: float,
        maximum_distance: Optional[
            float
        ] = None,
    ) -> List[VertexCandidate]:
        if maximum_distance is None:
            maximum_distance = (
                self.VERTEX_PICK_DISTANCE
            )

        selectable = (
            self._selectable_vertices()
        )

        candidates: List[
            VertexCandidate
        ] = []

        for point in selectable:
            projected = (
                self.projected_points.get(
                    point
                )
            )

            if projected is None:
                continue

            distance = math.hypot(
                mouse_x
                - projected.screen_x,
                mouse_y
                - projected.screen_y,
            )

            if distance > maximum_distance:
                continue

            candidates.append(
                VertexCandidate(
                    point=point,
                    distance=distance,
                    depth=projected.depth,
                )
            )

        candidates.sort(
            key=lambda candidate: (
                candidate.distance,
                candidate.depth,
                candidate.point,
            )
        )

        return candidates

    def _update_hovered_vertex(
        self,
        mouse_x: float,
        mouse_y: float,
        preserve_candidate: bool = True,
    ) -> None:
        old_point = (
            self.hovered_vertex
            if preserve_candidate
            else None
        )

        candidates = (
            self.find_vertex_candidates(
                mouse_x,
                mouse_y,
            )
        )

        self.vertex_candidates = candidates

        matching_indices = [
            index
            for index, candidate
            in enumerate(candidates)
            if candidate.point == old_point
        ]

        if matching_indices:
            self.vertex_candidate_index = (
                matching_indices[0]
            )
        else:
            self.vertex_candidate_index = 0

        if candidates:
            self.hovered_vertex = (
                candidates[
                    self.vertex_candidate_index
                ].point
            )
        else:
            self.hovered_vertex = None

    def _on_mouse_motion(
        self,
        event: tk.Event,
    ) -> None:
        self.mouse_position = (
            event.x,
            event.y,
        )

        if self.drag_mode is None:
            self._update_hovered_vertex(
                event.x,
                event.y,
            )
            self._request_redraw()

    def _on_mouse_leave(
        self,
        event: tk.Event,
    ) -> None:
        self.mouse_position = None
        self.hovered_vertex = None
        self.vertex_candidates = []
        self.vertex_candidate_index = 0

        self._request_redraw()

    def _on_cycle_vertex(
        self,
        event: tk.Event,
    ) -> str:
        if self.vertex_candidates:
            self.vertex_candidate_index = (
                self.vertex_candidate_index
                + 1
            ) % len(
                self.vertex_candidates
            )

            self.hovered_vertex = (
                self.vertex_candidates[
                    self.vertex_candidate_index
                ].point
            )

            self._request_redraw()

        return "break"

    # --------------------------------------------------------------
    # Left-click versus camera-drag handling
    # --------------------------------------------------------------

    def _on_left_press(
        self,
        event: tk.Event,
    ) -> None:
        self.drag_mode = "left-pending"

        self.left_press_position = (
            event.x,
            event.y,
        )

        self.last_mouse_position = (
            event.x,
            event.y,
        )

        self.mouse_position = (
            event.x,
            event.y,
        )

        self.canvas.focus_set()

    def _on_left_drag(
        self,
        event: tk.Event,
    ) -> None:
        """
        Rotate the cube through direct manipulation.

        The pointer must move beyond CLICK_DRAG_THRESHOLD before a
        press becomes a camera drag. Until then, it remains a potential
        vertex-selection click.

        The deltas are reversed before calling Camera3D.orbit(), so the
        cube follows the pointer rather than appearing to move opposite
        to it.
        """
        if (
            self.drag_mode
            not in {
                "left-pending",
                "orbit",
            }
            or self.last_mouse_position
            is None
            or self.left_press_position
            is None
        ):
            return

        if (
            self.drag_mode
            == "left-pending"
        ):
            movement = math.hypot(
                event.x
                - self.left_press_position[0],
                event.y
                - self.left_press_position[1],
            )

            if (
                movement
                < self.CLICK_DRAG_THRESHOLD
            ):
                return

            self.drag_mode = "orbit"
            self.view_description = (
                "Free view"
            )

        last_x, last_y = (
            self.last_mouse_position
        )

        pointer_delta_x = (
            event.x - last_x
        )

        pointer_delta_y = (
            event.y - last_y
        )

        # Reverse the view-orbit deltas to create direct cube movement.
        self.camera.orbit(
            delta_x=-pointer_delta_x,
            delta_y=-pointer_delta_y,
        )

        self.last_mouse_position = (
            event.x,
            event.y,
        )

        self.mouse_position = (
            event.x,
            event.y,
        )

        self._request_redraw()
        
        
    def _on_right_drag(
        self,
        event: tk.Event,
    ) -> None:
        """
        Roll the cube around the Z axis using direct manipulation.

        Horizontal movement is reversed before Camera3D.roll() is
        called, so the cube twists in the same direction as the drag.
        """
        if (
            self.drag_mode != "roll"
            or self.last_mouse_position
            is None
        ):
            return

        last_x, _ = (
            self.last_mouse_position
        )

        pointer_delta_x = (
            event.x - last_x
        )

        self.camera.roll(
            delta_x=-pointer_delta_x
        )

        self.last_mouse_position = (
            event.x,
            event.y,
        )

        self.mouse_position = (
            event.x,
            event.y,
        )

        self.view_description = (
            "Free view"
        )

        self._request_redraw()

    def _on_left_release(
        self,
        event: tk.Event,
    ) -> None:
        was_click = (
            self.drag_mode
            == "left-pending"
        )

        self.drag_mode = None
        self.last_mouse_position = None
        self.left_press_position = None

        self.mouse_position = (
            event.x,
            event.y,
        )

        # A drag may have changed every projected
        # screen coordinate.
        self.redraw()

        self._update_hovered_vertex(
            event.x,
            event.y,
            preserve_candidate=(
                not was_click
            ),
        )

        if was_click:
            self._select_hovered_vertex()



    def _on_drag_release(
        self,
        event: tk.Event,
    ) -> None:
        """
        Finish a Stage 5B right-button camera roll.

        Stage 4 recalculated a hovered edge after camera movement.
        Stage 5B must instead recalculate the selectable vertex beneath
        the pointer.
        """
        self.drag_mode = None
        self.last_mouse_position = None

        self.mouse_position = (
            event.x,
            event.y,
        )

        # Recalculate all projected coordinates after the camera roll.
        self.redraw()

        if (
            not self.game_ended
            and self.current_player == "human"
        ):
            self._update_hovered_vertex(
                mouse_x=event.x,
                mouse_y=event.y,
                preserve_candidate=False,
            )

        self._request_redraw()

    # --------------------------------------------------------------
    # Human face selection
    # --------------------------------------------------------------

    def _select_hovered_vertex(
        self,
    ) -> None:
        if self.game_ended:
            self.turn_message = (
                "The game has ended. Select "
                "New game to restart."
            )
            self._request_redraw()
            return

        if self.current_player != "human":
            self.turn_message = (
                "Please wait for the "
                "computer move."
            )
            self._request_redraw()
            return

        point = self.hovered_vertex

        if point is None:
            self.turn_message = (
                "No selectable vertex is "
                "close enough."
            )
            self._request_redraw()
            return

        if self.first_vertex is None:
            self.first_vertex = point

            self.valid_second_vertices = (
                self._valid_seconds_for(
                    point
                )
            )

            self.second_vertex = None
            self.pending_face_key = None

            self.turn_message = (
                "First corner selected. "
                "Choose a green opposite "
                "corner."
            )

            self._refresh_hover_after_selection()
            return

        if (
            point
            not in self.valid_second_vertices
        ):
            self.turn_message = (
                "That point is not an "
                "opposite corner of an "
                "available face."
            )
            self._request_redraw()
            return

        face_key = (
            self.board
            .face_key_from_opposite_vertices(
                self.first_vertex,
                point,
            )
        )

        if (
            self.board.faces[
                face_key
            ].is_claimed
        ):
            self.turn_message = (
                "That face has already "
                "been claimed."
            )
            self._request_redraw()
            return

        # Clicking the same second corner again
        # provides a quick confirmation.
        if (
            self.second_vertex == point
            and self.pending_face_key
            == face_key
        ):
            self.confirm_pending_move()
            return

        self.second_vertex = point
        self.pending_face_key = face_key

        self.turn_message = (
            "Face previewed. Press Enter, "
            "click Claim face, or click the "
            "second corner again."
        )

        self._request_redraw()

    def _refresh_hover_after_selection(
        self,
    ) -> None:
        self.hovered_vertex = None
        self.vertex_candidates = []
        self.vertex_candidate_index = 0

        if self.mouse_position is not None:
            self._update_hovered_vertex(
                *self.mouse_position
            )

        self._request_redraw()

    def confirm_pending_move(
        self,
    ) -> None:
        if (
            self.game_ended
            or self.current_player
            != "human"
            or self.first_vertex is None
            or self.second_vertex is None
            or self.pending_face_key
            is None
        ):
            return

        face = self.board.faces.get(
            self.pending_face_key
        )

        if (
            face is None
            or face.is_claimed
        ):
            self.turn_message = (
                "That face is no longer "
                "available."
            )

            self._clear_vertex_selection()
            self._request_redraw()
            return

        result = self._apply_face_move(
            face_key=(
                self.pending_face_key
            ),
            player="human",
        )

        self._continue_after_move(
            result
        )

    def cancel_selection_step(
        self,
    ) -> None:
        """
        Backspace works one step at a time.

        First press: discard the face preview.
        Second press: discard the first corner.
        """
        if self.pending_face_key is not None:
            self.second_vertex = None
            self.pending_face_key = None

            self.turn_message = (
                "Face preview cancelled. "
                "Choose another green corner."
            )

        elif self.first_vertex is not None:
            self.first_vertex = None
            self.valid_second_vertices.clear()

            self.turn_message = (
                "First corner cancelled. "
                "Choose a new first corner."
            )

        else:
            return

        self._refresh_hover_after_selection()

    def _clear_vertex_selection(
        self,
    ) -> None:
        self.first_vertex = None
        self.second_vertex = None
        self.pending_face_key = None

        self.valid_second_vertices.clear()

        self.hovered_vertex = None
        self.vertex_candidates = []
        self.vertex_candidate_index = 0

    # --------------------------------------------------------------
    # Move and turn handling
    # --------------------------------------------------------------

    def _apply_face_move(
        self,
        face_key: FaceKey,
        player: str,
    ) -> MoveResult:
        """
        Claim one face and report its incremental scoring result.
        """
        point_a, point_b = (
            self.board
            .opposite_vertices_for_face(
                face_key
            )
        )

        result = self.board.claim_face(
            point_a,
            point_b,
            player,
        )

        self.last_move_result = result

        player_name = (
            "You"
            if player == "human"
            else "Computer"
        )

        plane = self.board.faces[
            face_key
        ].plane

        self.turn_message = (
            f"{player_name} claimed "
            f"a {plane} face."
        )

        if result.points_added == 1:
            self.turn_message += (
                " 1 point added."
            )

        elif result.points_added > 1:
            self.turn_message += (
                f" {result.points_added} "
                "points added."
            )

        if result.scoring_cube_count == 1:
            self.turn_message += (
                " One cube increased in value."
            )

        elif result.scoring_cube_count > 1:
            self.turn_message += (
                f" {result.scoring_cube_count} "
                "cubes increased in value."
            )

        return result

    def _continue_after_move(
        self,
        result: MoveResult,
    ) -> None:
        """
        Apply the configured extra-turn rule, switch players, or end the
        game.
        """
        self._clear_vertex_selection()

        if self.board.game_is_over:
            self.end_game(
                reason=(
                    "All faces have been claimed."
                )
            )
            return

        if (
            self.board
            .move_earns_extra_turn(
                result
            )
        ):
            self.current_player = (
                result.player
            )

            self.turn_message += (
                " Extra turn awarded."
            )

        else:
            self.current_player = (
                "computer"
                if result.player == "human"
                else "human"
            )

            if (
                self.current_player
                == "human"
            ):
                self.turn_message += (
                    " Your turn."
                )

        self._request_redraw()

        if (
            self.current_player
            == "computer"
        ):
            self._schedule_computer_turn()

    def _schedule_computer_turn(
        self,
        delay_ms: Optional[int] = None,
    ) -> None:
        if self.game_ended:
            return

        if (
            self.computer_after_id
            is not None
        ):
            self.root.after_cancel(
                self.computer_after_id
            )

        if delay_ms is None:
            delay_ms = (
                self.COMPUTER_DELAY_MS
            )

        self.computer_after_id = (
            self.root.after(
                delay_ms,
                self._computer_turn,
            )
        )

    def _computer_turn(
        self,
    ) -> None:
        """
        Choose and apply one majority-aware computer face move.
        """
        self.computer_after_id = None

        if (
            self.game_ended
            or self.current_player
            != "computer"
        ):
            return

        face_key = choose_computer_face(
            self.board
        )

        if face_key is None:
            self.end_game(
                reason=(
                    "No legal face moves remain."
                )
            )
            return

        result = self._apply_face_move(
            face_key=face_key,
            player="computer",
        )

        self._continue_after_move(
            result
        )

    # --------------------------------------------------------------
    # Keyboard game commands
    # --------------------------------------------------------------

    def _on_confirm_key(
        self,
        event: tk.Event,
    ) -> str:
        self.confirm_pending_move()
        return "break"

    def _on_cancel_key(
        self,
        event: tk.Event,
    ) -> str:
        self.cancel_selection_step()
        return "break"

    def _on_end_game_key(
        self,
        event: tk.Event,
    ) -> str:
        self.end_game(
            reason="Game ended by player."
        )
        return "break"

    # --------------------------------------------------------------
    # New game and end game
    # --------------------------------------------------------------

    def end_game(
        self,
        reason: str = (
            "Game ended by player."
        ),
    ) -> None:
        if (
            self.computer_after_id
            is not None
        ):
            self.root.after_cancel(
                self.computer_after_id
            )
            self.computer_after_id = None

        self.game_ended = True
        self.current_player = None

        self._clear_vertex_selection()

        human_score = (
            self.board.scores["human"]
        )

        computer_score = (
            self.board.scores["computer"]
        )

        if human_score > computer_score:
            result_text = "You win."

        elif computer_score > human_score:
            result_text = (
                "Computer wins."
            )

        else:
            result_text = (
                "The result is a draw."
            )

        self.turn_message = (
            f"{reason} {result_text} "
            f"Final cube score "
            f"{human_score}-"
            f"{computer_score}."
        )

        self._request_redraw()

    def new_game(
        self,
    ) -> None:
        """
        Restart the currently active board size.

        The explicit New 2 x 2 and New 3 x 3 buttons normally call
        start_quick_game() or start_standard_game() directly. This
        method remains as a compatibility command.
        """
        self.change_board_size(
            self._current_board_dimensions()
        )

    # --------------------------------------------------------------
    # Information panel
    # --------------------------------------------------------------

    def _update_game_panel(
        self,
    ) -> None:
        """
        Update the complete Stage 8D game panel.

        This function updates:
        - turn information;
        - progressive scores;
        - cube and face counts;
        - scoring rules;
        - current selection or preview;
        - Claim and Back button states;
        - board-size controls;
        - explicit new-game button labels;
        - status message.
        """
        # --------------------------------------------------------------
        # Turn heading
        # --------------------------------------------------------------

        if self.game_ended:
            turn_text = "GAME ENDED"
            turn_colour = (
                self.PREVIEW_FACE_COLOUR
            )

        elif (
            self.current_player
            == "human"
        ):
            turn_text = "YOUR TURN"
            turn_colour = (
                self.HUMAN_FACE_COLOUR
            )

        else:
            turn_text = (
                "COMPUTER TURN"
            )
            turn_colour = (
                self.COMPUTER_FACE_COLOUR
            )

        self.turn_value_label.config(
            text=turn_text,
            fg=turn_colour,
        )

        # --------------------------------------------------------------
        # Overall score and board position
        # --------------------------------------------------------------

        contested_cubes = sum(
            self.board.is_cube_contested(
                cube_key
            )
            for cube_key
            in self.board.cubes
        )

        tied_cubes = sum(
            self.board.is_cube_tied(
                cube_key
            )
            for cube_key
            in self.board.cubes
        )

        badge_visibility = (
            "shown"
            if self.show_cube_badges
            else "hidden"
        )

        scoring_values = (
            self.board
            .scoring_rules
            .cube_values
        )

        dimensions = (
            self._current_board_dimensions()
        )

        self.score_value_label.config(
            text=(
                f"Board:             "
                f"{dimensions[0]} x "
                f"{dimensions[1]} x "
                f"{dimensions[2]}\n"
                f"Human score:       "
                f"{self.board.scores['human']:2d}\n"
                f"Computer score:    "
                f"{self.board.scores['computer']:2d}\n"
                f"Contested cubes:   "
                f"{contested_cubes:2d}\n"
                f"Tied cubes:        "
                f"{tied_cubes:2d}\n"
                f"Faces remaining:   "
                f"{len(self.board.available_faces()):3d}\n"
                f"Cube labels:       "
                f"{badge_visibility}\n\n"
                f"4 faces = "
                f"{scoring_values[4]} pt\n"
                f"5 faces = "
                f"{scoring_values[5]} pts\n"
                f"6 faces = "
                f"{scoring_values[6]} pts"
            )
        )

        # --------------------------------------------------------------
        # Selection, preview or hover information
        # --------------------------------------------------------------

        preview_face_key = (
            self._current_preview_face()
        )

        if preview_face_key is not None:
            face = self.board.faces[
                preview_face_key
            ]

            immediate_points = (
                self.board
                .face_score_increment(
                    preview_face_key,
                    "human",
                )
            )

            affected_lines = []

            for cube_key in sorted(
                face.cube_keys
            ):
                status = (
                    self.board
                    .cube_display_status(
                        cube_key=(
                            cube_key
                        ),
                        preview_face_key=(
                            preview_face_key
                        ),
                        preview_player=(
                            "human"
                        ),
                    )
                )

                affected_lines.append(
                    (
                        f"{cube_key}: "
                        f"H{status.human_faces} "
                        f"C{status.computer_faces} "
                        f"U{status.unclaimed_faces} "
                        f"+{status.preview_points}"
                    )
                )

            selection_text = (
                "FACE PREVIEW\n"
                f"Plane: {face.plane}\n"
                f"Move value: "
                f"+{immediate_points}\n\n"
                "Affected cubes:\n"
                + "\n".join(
                    affected_lines
                )
                + "\n\nEnter confirms."
            )

            selection_colour = (
                self.PREVIEW_FACE_COLOUR
            )

        elif (
            self.first_vertex
            is not None
        ):
            selection_text = (
                "FIRST VERTEX SELECTED\n"
                f"{self.first_vertex}\n\n"
                "Green choices: "
                f"{len(self.valid_second_vertices)}\n"
                "Hover over a green vertex "
                "to preview the affected cubes."
            )

            selection_colour = (
                self.VALID_SECOND_FILL
            )

        elif (
            self.hovered_cube_key
            is not None
        ):
            status = (
                self.board
                .cube_display_status(
                    self.hovered_cube_key
                )
            )

            selection_text = (
                "CUBE UNDER POINTER\n"
                f"{self.hovered_cube_key}\n"
                f"Human faces:    "
                f"{status.human_faces}\n"
                f"Computer faces: "
                f"{status.computer_faces}\n"
                f"Unclaimed:      "
                f"{status.unclaimed_faces}\n"
                f"Human value:    "
                f"{status.human_value}\n"
                f"Computer value: "
                f"{status.computer_value}"
            )

            selection_colour = (
                self.CUBE_HOVER_EDGE_COLOUR
            )

        elif (
            self.hovered_vertex
            is not None
        ):
            candidate_count = len(
                self.vertex_candidates
            )

            selection_text = (
                "SELECTABLE FIRST VERTEX\n"
                f"{self.hovered_vertex}\n"
                f"Candidate "
                f"{self.vertex_candidate_index + 1} "
                f"of {candidate_count}\n"
                "Click to select."
            )

            selection_colour = (
                self.FIRST_OPTION_OUTLINE
            )

        elif (
            not self.game_ended
            and self.current_player
            == "human"
        ):
            selection_text = (
                "CHOOSE FIRST VERTEX\n"
                f"{len(self._selectable_vertices())} "
                "cyan vertices selectable.\n\n"
                "Cube badges show:\n"
                "H = Human faces\n"
                "C = Computer faces\n"
                "U = Unclaimed faces"
            )

            selection_colour = (
                self.FIRST_OPTION_OUTLINE
            )

        else:
            selection_text = (
                "No vertex selectable."
            )

            selection_colour = (
                self.MUTED_TEXT_COLOUR
            )

        self.selection_value_label.config(
            text=selection_text,
            fg=selection_colour,
        )

        # --------------------------------------------------------------
        # Move-button states
        # --------------------------------------------------------------

        can_confirm = (
            not self.game_ended
            and self.current_player
            == "human"
            and self.pending_face_key
            is not None
        )

        can_cancel = (
            not self.game_ended
            and self.current_player
            == "human"
            and (
                self.first_vertex
                is not None
                or self.pending_face_key
                is not None
            )
        )

        self.confirm_button.config(
            state=(
                tk.NORMAL
                if can_confirm
                else tk.DISABLED
            )
        )

        self.cancel_button.config(
            state=(
                tk.NORMAL
                if can_cancel
                else tk.DISABLED
            )
        )

        # --------------------------------------------------------------
        # Board and new-game controls
        # --------------------------------------------------------------

        self._update_board_size_controls()
        self._update_new_game_buttons()

        # --------------------------------------------------------------
        # Status message
        # --------------------------------------------------------------

        self.status_label.config(
            text=self.turn_message
        )

    # --------------------------------------------------------------
    # Complete Stage 5B redraw
    # --------------------------------------------------------------

    def redraw(
        self,
    ) -> None:
        """
        Redraw the complete Stage 8B view.
        """
        self.redraw_after_id = None

        self.canvas.delete(
            "all"
        )

        self.projected_points = (
            self.calculate_projected_points()
        )

        if (
            self.mouse_position is not None
            and self.drag_mode is None
            and not self.game_ended
            and self.current_player
            == "human"
        ):
            self._update_hovered_vertex(
                *self.mouse_position,
                preserve_candidate=True,
            )

        else:
            self.hovered_vertex = None
            self.vertex_candidates = []
            self.vertex_candidate_index = 0

        self._draw_background_grid()
        self._draw_face_layers()
        self._draw_wireframe_edges()
        self._draw_stage7_vertices()

        # Highlight the complete cube associated with a hovered badge.
        self._draw_hovered_cube_outline()

        # Badges remain above the board for legibility.
        self._draw_cube_badges()

        self._draw_canvas_labels()

        self._update_camera_panel()
        self._update_game_panel()

    # --------------------------------------------------------------
    # Face drawing
    # --------------------------------------------------------------

    def _face_depth(
        self,
        face_key: FaceKey,
    ) -> float:
        return sum(
            self.projected_points[
                point
            ].depth
            for point in face_key
        ) / 4.0

    def _face_coordinates(
        self,
        face_key: FaceKey,
    ) -> List[float]:
        face = self.board.faces[
            face_key
        ]

        coordinates: List[float] = []

        for point in face.ordered_points:
            projected = (
                self.projected_points[
                    point
                ]
            )

            coordinates.extend(
                (
                    projected.screen_x,
                    projected.screen_y,
                )
            )

        return coordinates

    def _hover_preview_face(
        self,
    ) -> Optional[FaceKey]:
        if (
            self.pending_face_key
            is not None
            or self.first_vertex is None
            or self.hovered_vertex is None
            or self.hovered_vertex
            not in self.valid_second_vertices
        ):
            return None

        try:
            return (
                self.board
                .face_key_from_opposite_vertices(
                    self.first_vertex,
                    self.hovered_vertex,
                )
            )
        except ValueError:
            return None

    def _draw_face_layers(self) -> None:
        owned_face_keys = [
            face_key
            for face_key, face
            in self.board.faces.items()
            if face.owner is not None
        ]

        owned_face_keys.sort(
            key=self._face_depth,
            reverse=True,
        )

        for face_key in owned_face_keys:
            face = self.board.faces[
                face_key
            ]

            fill = (
                self.HUMAN_FACE_COLOUR
                if face.owner == "human"
                else self.COMPUTER_FACE_COLOUR
            )

            self.canvas.create_polygon(
                *self._face_coordinates(
                    face_key
                ),
                fill=fill,
                outline=fill,
                width=1,
                stipple="gray25",
                tags=(
                    "claimed_face",
                    face.owner,
                ),
            )

        preview_key = (
            self.pending_face_key
            or self._hover_preview_face()
        )

        if preview_key is not None:
            self.canvas.create_polygon(
                *self._face_coordinates(
                    preview_key
                ),
                fill=(
                    self.PREVIEW_FACE_COLOUR
                ),
                outline=(
                    self.PREVIEW_FACE_OUTLINE
                ),
                width=4,
                stipple="gray25",
                tags=("face_preview",),
            )

    def _vertex_display_state(
        self,
        point: Point3D,
        first_options: Set[Point3D],
    ) -> str:
        """
        Return the visual state for one lattice vertex.

        Keeping this decision separate from the drawing code makes the
        Stage 7A display rules easier to test.
        """
        if point == self.second_vertex:
            return "selected-second"

        if point == self.first_vertex:
            return "selected-first"

        if point == self.hovered_vertex:
            if self.first_vertex is None:
                if point in first_options:
                    return "hover-first"

            elif (
                point
                in self.valid_second_vertices
            ):
                return "hover-second"

        if self.first_vertex is not None:
            if (
                point
                in self.valid_second_vertices
            ):
                return "valid-second"

            return "invalid"

        if point in first_options:
            return "first-option"

        return "invalid"




    # --------------------------------------------------------------
    # Wireframe and vertex drawing
    # --------------------------------------------------------------

    def _draw_wireframe_edges(
        self,
    ) -> None:
        sorted_edges = sorted(
            self.board.edges.values(),
            key=lambda edge: (
                self.projected_points[
                    edge.point_a
                ].depth
                + self.projected_points[
                    edge.point_b
                ].depth
            ) / 2.0,
            reverse=True,
        )

        for edge in sorted_edges:
            point_a = (
                self.projected_points[
                    edge.point_a
                ]
            )

            point_b = (
                self.projected_points[
                    edge.point_b
                ]
            )

            colour = self._edge_colour(
                edge.axis
            )

            self.canvas.create_line(
                point_a.screen_x,
                point_a.screen_y,
                point_b.screen_x,
                point_b.screen_y,
                fill=(
                    self.EDGE_OUTLINE_COLOUR
                ),
                width=7,
                capstyle=tk.ROUND,
                tags=(
                    "lattice_edge",
                    edge.axis,
                ),
            )

            self.canvas.create_line(
                point_a.screen_x,
                point_a.screen_y,
                point_b.screen_x,
                point_b.screen_y,
                fill=colour,
                width=(
                    self.NORMAL_EDGE_WIDTH
                ),
                capstyle=tk.ROUND,
                tags=(
                    "lattice_edge",
                    edge.axis,
                ),
            )

    def _draw_stage7_vertices(
        self,
    ) -> None:
        """
        Draw vertices according to their current legal-selection state.

        Before the first click, legal first vertices appear as cyan
        rings. After the first click, legal opposite corners become
        bright green and all invalid vertices are dimmed.
        """
        first_options = set()

        if (
            not self.game_ended
            and self.current_player == "human"
            and self.first_vertex is None
        ):
            first_options = (
                self._selectable_vertices()
            )

        points = sorted(
            self.board.points,
            key=lambda point: (
                self.projected_points[
                    point
                ].depth
            ),
            reverse=True,
        )

        for point in points:
            projected = (
                self.projected_points[
                    point
                ]
            )

            state = (
                self._vertex_display_state(
                    point,
                    first_options,
                )
            )

            if state == "first-option":
                radius = (
                    self.FIRST_OPTION_RADIUS
                )

                fill = (
                    self.FIRST_OPTION_FILL
                )

                outline = (
                    self.FIRST_OPTION_OUTLINE
                )

                outline_width = 2

            elif state == "valid-second":
                radius = (
                    self.VALID_SECOND_RADIUS
                )

                fill = (
                    self.VALID_SECOND_FILL
                )

                outline = (
                    self.VALID_SECOND_OUTLINE
                )

                outline_width = 2

            elif state == "selected-first":
                radius = (
                    self.SELECTED_VERTEX_RADIUS
                )

                fill = (
                    self.SELECTED_FIRST_FILL
                )

                outline = (
                    self.SELECTED_FIRST_OUTLINE
                )

                outline_width = 4

            elif state == "selected-second":
                radius = (
                    self.SELECTED_VERTEX_RADIUS
                )

                fill = (
                    self.SELECTED_SECOND_FILL
                )

                outline = (
                    self.SELECTED_SECOND_OUTLINE
                )

                outline_width = 4

            elif state == "hover-first":
                radius = (
                    self.HOVER_VERTEX_RADIUS
                )

                fill = (
                    self.HOVER_FIRST_FILL
                )

                outline = (
                    self.HOVER_FIRST_OUTLINE
                )

                outline_width = 3

            elif state == "hover-second":
                radius = (
                    self.HOVER_VERTEX_RADIUS
                )

                fill = (
                    self.HOVER_SECOND_FILL
                )

                outline = (
                    self.HOVER_SECOND_OUTLINE
                )

                outline_width = 4

            else:
                radius = (
                    self.INVALID_VERTEX_RADIUS
                )

                fill = (
                    self.INVALID_VERTEX_FILL
                )

                outline = (
                    self.INVALID_VERTEX_OUTLINE
                )

                outline_width = 1

            # Draw an outer glow for the active pointer candidate.
            if state in {
                "hover-first",
                "hover-second",
            }:
                glow_radius = (
                    radius + 5
                )

                glow_colour = (
                    self.FIRST_OPTION_OUTLINE
                    if state == "hover-first"
                    else self.VALID_SECOND_FILL
                )

                self.canvas.create_oval(
                    projected.screen_x
                    - glow_radius,
                    projected.screen_y
                    - glow_radius,
                    projected.screen_x
                    + glow_radius,
                    projected.screen_y
                    + glow_radius,
                    fill="",
                    outline=glow_colour,
                    width=2,
                    tags=(
                        "vertex_hover_glow",
                    ),
                )

            self.canvas.create_oval(
                projected.screen_x - radius,
                projected.screen_y - radius,
                projected.screen_x + radius,
                projected.screen_y + radius,
                fill=fill,
                outline=outline,
                width=outline_width,
                tags=(
                    "lattice_vertex",
                    f"vertex_{state}",
                ),
            )

    def _draw_canvas_labels(
        self,
    ) -> None:
        """
        Draw Stage 8B selection and cube-badge guidance.
        """
        self.canvas.create_text(
            18,
            18,
            anchor="nw",
            text=(
                self.view_description.upper()
            ),
            font=(
                "Segoe UI",
                10,
                "bold",
            ),
            fill=self.MUTED_TEXT_COLOUR,
        )

        if self.game_ended:
            instruction = (
                "GAME ENDED  •  "
                "Select New game to restart."
            )

            detail = (
                "C toggles cube labels."
            )

            colour = (
                self.PREVIEW_FACE_COLOUR
            )

        elif (
            self.current_player
            == "computer"
        ):
            instruction = (
                "COMPUTER TURN  •  "
                "Please wait"
            )

            detail = (
                "Cube labels show "
                "Human / Computer / Unclaimed faces."
            )

            colour = (
                self.COMPUTER_FACE_COLOUR
            )

        elif (
            self.first_vertex
            is None
        ):
            instruction = (
                "YOUR TURN  •  "
                "Select a cyan vertex"
            )

            detail = (
                "Cube labels: "
                "H = Human, C = Computer, "
                "U = Unclaimed  •  C toggles labels"
            )

            colour = (
                self.FIRST_OPTION_OUTLINE
            )

        elif (
            self.pending_face_key
            is None
        ):
            instruction = (
                "SELECT SECOND CORNER  •  "
                "Choose a green vertex"
            )

            detail = (
                "A green badge border shows a cube "
                "whose value would increase."
            )

            colour = (
                self.VALID_SECOND_FILL
            )

        else:
            instruction = (
                "FACE READY  •  "
                "Enter or Claim face confirms"
            )

            detail = (
                "Badge + values show the immediate "
                "score increase."
            )

            colour = (
                self.PREVIEW_FACE_COLOUR
            )

        self.canvas.create_text(
            18,
            40,
            anchor="nw",
            text=instruction,
            font=(
                "Segoe UI",
                9,
                "bold",
            ),
            fill=colour,
        )

        self.canvas.create_text(
            18,
            60,
            anchor="nw",
            text=detail,
            font=(
                "Segoe UI",
                8,
            ),
            fill="#6F8297",
        )

# ----------------------------------------------------------------------
# Automated unit tests
# ----------------------------------------------------------------------

class TestCanonicalHelpers(unittest.TestCase):

    def test_canonical_edge_has_consistent_order(self) -> None:
        edge_1 = canonical_edge((0, 0, 0), (1, 0, 0))
        edge_2 = canonical_edge((1, 0, 0), (0, 0, 0))

        self.assertEqual(edge_1, edge_2)

    def test_edge_cannot_join_point_to_itself(self) -> None:
        with self.assertRaises(ValueError):
            canonical_edge((0, 0, 0), (0, 0, 0))

    def test_adjacent_points(self) -> None:
        self.assertTrue(
            points_are_adjacent((0, 0, 0), (1, 0, 0))
        )
        self.assertTrue(
            points_are_adjacent((2, 1, 0), (2, 1, 1))
        )

    def test_diagonal_points_are_not_adjacent(self) -> None:
        self.assertFalse(
            points_are_adjacent((0, 0, 0), (1, 1, 0))
        )


class TestSingleCubeLattice(
    unittest.TestCase
):

    def setUp(self) -> None:
        self.board = Lattice3D(
            1,
            1,
            1,
        )

    def _claim_face_key(
        self,
        face_key: FaceKey,
        player: str,
    ) -> MoveResult:
        (
            point_a,
            point_b,
        ) = (
            self.board.opposite_vertices_for_face(
                face_key
            )
        )

        return self.board.claim_face(
            point_a,
            point_b,
            player,
        )

    def test_single_cube_counts(
        self,
    ) -> None:
        self.assertEqual(
            len(self.board.points),
            8,
        )

        self.assertEqual(
            len(self.board.edges),
            12,
        )

        self.assertEqual(
            len(self.board.faces),
            6,
        )

        self.assertEqual(
            len(self.board.cubes),
            1,
        )

    def test_all_faces_have_four_edges(
        self,
    ) -> None:
        for face in self.board.faces.values():
            self.assertEqual(
                len(face.edge_keys),
                4,
            )

            self.assertEqual(
                len(set(face.edge_keys)),
                4,
            )

    def test_all_cube_faces_exist(
        self,
    ) -> None:
        cube = self.board.cubes[
            (0, 0, 0)
        ]

        self.assertEqual(
            len(cube.face_keys),
            6,
        )

        for face_key in cube.face_keys:
            self.assertIn(
                face_key,
                self.board.faces,
            )

    def test_xy_vertices_resolve_to_face(
        self,
    ) -> None:
        face_key = (
            self.board.face_key_from_opposite_vertices(
                (0, 0, 0),
                (1, 1, 0),
            )
        )

        self.assertEqual(
            self.board.faces[
                face_key
            ].plane,
            "XY",
        )

    def test_xz_vertices_resolve_to_face(
        self,
    ) -> None:
        face_key = (
            self.board.face_key_from_opposite_vertices(
                (0, 0, 0),
                (1, 0, 1),
            )
        )

        self.assertEqual(
            self.board.faces[
                face_key
            ].plane,
            "XZ",
        )

    def test_yz_vertices_resolve_to_face(
        self,
    ) -> None:
        face_key = (
            self.board.face_key_from_opposite_vertices(
                (0, 0, 0),
                (0, 1, 1),
            )
        )

        self.assertEqual(
            self.board.faces[
                face_key
            ].plane,
            "YZ",
        )

    def test_adjacent_vertices_are_rejected(
        self,
    ) -> None:
        with self.assertRaises(
            ValueError
        ):
            self.board.face_key_from_opposite_vertices(
                (0, 0, 0),
                (1, 0, 0),
            )

    def test_cube_diagonal_is_rejected(
        self,
    ) -> None:
        with self.assertRaises(
            ValueError
        ):
            self.board.face_key_from_opposite_vertices(
                (0, 0, 0),
                (1, 1, 1),
            )

    def test_claiming_face_does_not_score(
        self,
    ) -> None:
        face_key = next(
            iter(self.board.faces)
        )

        result = self._claim_face_key(
            face_key,
            "human",
        )

        self.assertEqual(
            result.cubes_scored,
            0,
        )

        self.assertFalse(
            result.earns_extra_turn
        )

        self.assertEqual(
            self.board.scores["human"],
            0,
        )

        self.assertEqual(
            self.board.faces[
                face_key
            ].owner,
            "human",
        )

    def test_face_cannot_be_claimed_twice(
        self,
    ) -> None:
        face_key = next(
            iter(self.board.faces)
        )

        self._claim_face_key(
            face_key,
            "human",
        )

        (
            point_a,
            point_b,
        ) = (
            self.board.opposite_vertices_for_face(
                face_key
            )
        )

        with self.assertRaises(
            ValueError
        ):
            self.board.claim_face(
                point_a,
                point_b,
                "computer",
            )

    def test_unknown_player_is_rejected(
        self,
    ) -> None:
        face_key = next(
            iter(self.board.faces)
        )

        (
            point_a,
            point_b,
        ) = (
            self.board.opposite_vertices_for_face(
                face_key
            )
        )

        with self.assertRaises(
            ValueError
        ):
            self.board.claim_face(
                point_a,
                point_b,
                "robot",
            )

    def test_four_faces_secure_cube(
        self,
    ) -> None:
        cube = self.board.cubes[
            (0, 0, 0)
        ]

        results: List[
            MoveResult
        ] = []

        for face_key in cube.face_keys[:4]:
            results.append(
                self._claim_face_key(
                    face_key,
                    "human",
                )
            )

        # The first three faces do not score.
        for result in results[:3]:
            self.assertEqual(
                result.cubes_scored,
                0,
            )

            self.assertFalse(
                result.earns_extra_turn
            )

        # The fourth face secures the cube.
        final_result = results[-1]

        self.assertEqual(
            final_result.completed_cubes,
            [(0, 0, 0)],
        )

        self.assertEqual(
            final_result.cubes_scored,
            1,
        )

        self.assertTrue(
            final_result.earns_extra_turn
        )

        self.assertEqual(
            self.board.scores["human"],
            1,
        )

        self.assertEqual(
            self.board.cube_owner(
                (0, 0, 0)
            ),
            "human",
        )


    def test_shared_face_secures_two_cubes(
        self,
    ) -> None:
        board = Lattice3D(
            2,
            1,
            1,
        )

        left_cube = board.cubes[
            (0, 0, 0)
        ]

        right_cube = board.cubes[
            (1, 0, 0)
        ]

        shared_face_key = next(
            face_key
            for face_key
            in left_cube.face_keys
            if face_key
            in right_cube.face_keys
        )

        # Select three non-shared faces from each cube. The shared face
        # will become the fourth human face for both cubes.
        left_setup_faces = [
            face_key
            for face_key
            in left_cube.face_keys
            if face_key != shared_face_key
        ][:3]

        right_setup_faces = [
            face_key
            for face_key
            in right_cube.face_keys
            if face_key != shared_face_key
        ][:3]

        setup_faces = (
            left_setup_faces
            + right_setup_faces
        )

        # The two cubes have no other shared face, but use dict ordering
        # defensively in case a face appears twice.
        unique_setup_faces = list(
            dict.fromkeys(setup_faces)
        )

        for face_key in unique_setup_faces:
            point_a, point_b = (
                board.opposite_vertices_for_face(
                    face_key
                )
            )

            result = board.claim_face(
                point_a,
                point_b,
                "human",
            )

            self.assertEqual(
                result.cubes_scored,
                0,
            )

        point_a, point_b = (
            board.opposite_vertices_for_face(
                shared_face_key
            )
        )

        result = board.claim_face(
            point_a,
            point_b,
            "human",
        )

        self.assertEqual(
            set(
                result.completed_cubes
            ),
            {
                (0, 0, 0),
                (1, 0, 0),
            },
        )

        self.assertEqual(
            result.cubes_scored,
            2,
        )

        self.assertTrue(
            result.earns_extra_turn
        )

        self.assertEqual(
            board.scores["human"],
            2,
        )


    def test_three_faces_do_not_secure_cube(
        self,
    ) -> None:
        cube = self.board.cubes[
            (0, 0, 0)
        ]

        for face_key in cube.face_keys[:3]:
            result = (
                self._claim_face_key(
                    face_key,
                    "human",
                )
            )

        self.assertEqual(
            result.cubes_scored,
            0,
        )

        self.assertEqual(
            self.board.scores["human"],
            0,
        )

        self.assertIsNone(
            self.board.cube_owner(
                (0, 0, 0)
            )
        )

        self.assertFalse(
            self.board.is_cube_complete(
                (0, 0, 0)
            )
        )

    def test_cube_ownership_remains_locked(
        self,
    ) -> None:
        cube = self.board.cubes[
            (0, 0, 0)
        ]

        # Human secures the cube with four faces.
        for face_key in cube.face_keys[:4]:
            self._claim_face_key(
                face_key,
                "human",
            )

        # Computer may still claim the remaining faces, but cannot take
        # ownership or cause the cube to score again.
        remaining_results = []

        for face_key in cube.face_keys[4:]:
            remaining_results.append(
                self._claim_face_key(
                    face_key,
                    "computer",
                )
            )

        self.assertTrue(
            all(
                result.cubes_scored == 0
                for result
                in remaining_results
            )
        )

        self.assertEqual(
            self.board.cube_owner(
                (0, 0, 0)
            ),
            "human",
        )

        self.assertEqual(
            self.board.scores,
            {
                "human": 1,
                "computer": 0,
            },
        )

    def test_three_three_split_is_tied(
        self,
    ) -> None:
        cube = self.board.cubes[
            (0, 0, 0)
        ]

        for index, face_key in enumerate(
            cube.face_keys
        ):
            player = (
                "human"
                if index < 3
                else "computer"
            )

            result = self._claim_face_key(
                face_key,
                player,
            )

        self.assertEqual(
            result.cubes_scored,
            0,
        )

        self.assertEqual(
            self.board.scores,
            {
                "human": 0,
                "computer": 0,
            },
        )

        self.assertIsNone(
            self.board.cube_owner(
                (0, 0, 0)
            )
        )

        self.assertTrue(
            self.board.is_cube_tied(
                (0, 0, 0)
            )
        )

        self.assertFalse(
            self.board.is_cube_contested(
                (0, 0, 0)
            )
        )

    def test_mixed_incomplete_cube_is_contested(
        self,
    ) -> None:
        cube = self.board.cubes[
            (0, 0, 0)
        ]

        self._claim_face_key(
            cube.face_keys[0],
            "human",
        )

        self._claim_face_key(
            cube.face_keys[1],
            "computer",
        )

        self.assertIsNone(
            self.board.cube_owner(
                (0, 0, 0)
            )
        )

        self.assertTrue(
            self.board.is_cube_contested(
                (0, 0, 0)
            )
        )

        self.assertFalse(
            self.board.is_cube_tied(
                (0, 0, 0)
            )
        )

        # Compatibility behaviour until Stage 6B removes the old
        # "blocked" display.
        self.assertFalse(
            self.board.is_cube_blocked(
                (0, 0, 0)
            )
        )

    def test_cube_face_counts(
        self,
    ) -> None:
        cube = self.board.cubes[
            (0, 0, 0)
        ]

        self._claim_face_key(
            cube.face_keys[0],
            "human",
        )

        self._claim_face_key(
            cube.face_keys[1],
            "human",
        )

        self._claim_face_key(
            cube.face_keys[2],
            "computer",
        )

        self.assertEqual(
            self.board.cube_face_counts(
                (0, 0, 0)
            ),
            {
                "human": 2,
                "computer": 1,
            },
        )

    def test_reset_game(
        self,
    ) -> None:
        face_key = next(
            iter(self.board.faces)
        )

        self._claim_face_key(
            face_key,
            "human",
        )

        self.board.reset_game()

        self.assertEqual(
            len(
                self.board.claimed_faces()
            ),
            0,
        )

        self.assertEqual(
            len(
                self.board.available_faces()
            ),
            6,
        )

        self.assertEqual(
            self.board.scores,
            {
                "human": 0,
                "computer": 0,
            },
        )

        for face in self.board.faces.values():
            self.assertIsNone(
                face.owner
            )

class TestStage6AMajorityScoring(
    unittest.TestCase
):
    """
    Tests for four-of-six majority cube ownership.
    """

    @staticmethod
    def claim_face_key(
        board: Lattice3D,
        face_key: FaceKey,
        player: str,
    ) -> MoveResult:
        point_a, point_b = (
            board.opposite_vertices_for_face(
                face_key
            )
        )

        return board.claim_face(
            point_a,
            point_b,
            player,
        )

    def test_four_two_split_belongs_to_human(
        self,
    ) -> None:
        board = Lattice3D(1, 1, 1)
        cube = board.cubes[(0, 0, 0)]

        for face_key in cube.face_keys[:4]:
            self.claim_face_key(
                board,
                face_key,
                "human",
            )

        for face_key in cube.face_keys[4:]:
            self.claim_face_key(
                board,
                face_key,
                "computer",
            )

        self.assertEqual(
            board.cube_face_counts(
                (0, 0, 0)
            ),
            {
                "human": 4,
                "computer": 2,
            },
        )

        self.assertEqual(
            board.cube_owner(
                (0, 0, 0)
            ),
            "human",
        )

        self.assertEqual(
            board.scores["human"],
            1,
        )

    def test_two_four_split_belongs_to_computer(
        self,
    ) -> None:
        board = Lattice3D(1, 1, 1)
        cube = board.cubes[(0, 0, 0)]

        for face_key in cube.face_keys[:2]:
            self.claim_face_key(
                board,
                face_key,
                "human",
            )

        for face_key in cube.face_keys[2:]:
            self.claim_face_key(
                board,
                face_key,
                "computer",
            )

        self.assertEqual(
            board.cube_owner(
                (0, 0, 0)
            ),
            "computer",
        )

        self.assertEqual(
            board.scores["computer"],
            1,
        )

    def test_three_two_one_remaining_is_contested(
        self,
    ) -> None:
        board = Lattice3D(1, 1, 1)
        cube = board.cubes[(0, 0, 0)]

        for face_key in cube.face_keys[:3]:
            self.claim_face_key(
                board,
                face_key,
                "human",
            )

        for face_key in cube.face_keys[3:5]:
            self.claim_face_key(
                board,
                face_key,
                "computer",
            )

        self.assertIsNone(
            board.cube_owner(
                (0, 0, 0)
            )
        )

        self.assertTrue(
            board.is_cube_contested(
                (0, 0, 0)
            )
        )

        self.assertFalse(
            board.is_cube_tied(
                (0, 0, 0)
            )
        )

    def test_reset_removes_secured_cube(
        self,
    ) -> None:
        board = Lattice3D(1, 1, 1)
        cube = board.cubes[(0, 0, 0)]

        for face_key in cube.face_keys[:4]:
            self.claim_face_key(
                board,
                face_key,
                "human",
            )

        self.assertEqual(
            board.scores["human"],
            1,
        )

        board.reset_game()

        self.assertEqual(
            board.scores,
            {
                "human": 0,
                "computer": 0,
            },
        )

        self.assertEqual(
            board._completed_cube_owners,
            {},
        )

        self.assertIsNone(
            board.cube_owner(
                (0, 0, 0)
            )
        )


class TestStage6AInstallation(
    unittest.TestCase
):
    """
    Confirm that the complete Stage 6A model API is installed.
    """

    def test_required_stage6a_methods_exist(
        self,
    ) -> None:
        required_methods = (
            "cube_face_counts",
            "cube_owner",
            "is_cube_complete",
            "is_cube_tied",
            "is_cube_contested",
            "is_cube_blocked",
            "claim_face",
            "reset_game",
            "summary",
        )

        missing_methods = [
            method_name
            for method_name in required_methods
            if method_name
            not in Lattice3D.__dict__
        ]

        self.assertEqual(
            missing_methods,
            [],
            (
                "Missing Stage 6A methods: "
                f"{missing_methods}"
            ),
        )

    def test_game_is_over_property_exists(
        self,
    ) -> None:
        self.assertIsInstance(
            Lattice3D.__dict__.get(
                "game_is_over"
            ),
            property,
            (
                "Lattice3D.game_is_over must "
                "remain a property."
            ),
        )

    def test_majority_scoring_state_exists(
        self,
    ) -> None:
        board = Lattice3D(
            1,
            1,
            1,
        )

        self.assertTrue(
            hasattr(
                board,
                "_completed_cube_owners",
            )
        )

        self.assertEqual(
            board._completed_cube_owners,
            {},
        )

        self.assertEqual(
            board.scores,
            {
                "human": 0,
                "computer": 0,
            },
        )


class TestTwoByTwoByTwoLattice(unittest.TestCase):

    def setUp(self) -> None:
        self.board = Lattice3D(2, 2, 2)

    def test_standard_board_counts(self) -> None:
        self.assertEqual(len(self.board.points), 27)
        self.assertEqual(len(self.board.edges), 54)
        self.assertEqual(len(self.board.faces), 36)
        self.assertEqual(len(self.board.cubes), 8)

    def test_expected_counts_match_generated_counts(self) -> None:
        self.assertEqual(
            len(self.board.points),
            self.board.expected_point_count,
        )
        self.assertEqual(
            len(self.board.edges),
            self.board.expected_edge_count,
        )
        self.assertEqual(
            len(self.board.faces),
            self.board.expected_face_count,
        )
        self.assertEqual(
            len(self.board.cubes),
            self.board.expected_cube_count,
        )

    def test_axis_edge_counts(self) -> None:
        counts = {
            axis: sum(
                edge.axis == axis
                for edge in self.board.edges.values()
            )
            for axis in ("X", "Y", "Z")
        }

        self.assertEqual(counts["X"], 18)
        self.assertEqual(counts["Y"], 18)
        self.assertEqual(counts["Z"], 18)

    def test_plane_face_counts(self) -> None:
        counts = {
            plane: sum(
                face.plane == plane
                for face in self.board.faces.values()
            )
            for plane in ("XY", "XZ", "YZ")
        }

        self.assertEqual(counts["XY"], 12)
        self.assertEqual(counts["XZ"], 12)
        self.assertEqual(counts["YZ"], 12)

    def test_internal_edge_touches_four_faces(self) -> None:
        internal_edge_key = canonical_edge(
            (0, 1, 1),
            (1, 1, 1),
        )

        internal_edge = self.board.edges[internal_edge_key]

        self.assertEqual(len(internal_edge.face_keys), 4)

    def test_internal_face_touches_two_cubes(self) -> None:
        # XY face in the internal z=1 plane.
        face_key = canonical_face(
            (
                (0, 0, 1),
                (1, 0, 1),
                (1, 1, 1),
                (0, 1, 1),
            )
        )

        face = self.board.faces[face_key]

        self.assertEqual(len(face.cube_keys), 2)

class TestFaceClaimingAcrossCubes(
    unittest.TestCase
):

    

    def test_game_ends_when_faces_claimed(
        self,
    ) -> None:
        board = Lattice3D(
            1,
            1,
            1,
        )

        self.assertFalse(
            board.game_is_over
        )

        for face_key in list(
            board.available_faces()
        ):
            (
                point_a,
                point_b,
            ) = (
                board.opposite_vertices_for_face(
                    face_key
                )
            )

            board.claim_face(
                point_a,
                point_b,
                "human",
            )

        self.assertTrue(
            board.game_is_over
        )

    def test_three_by_three_board_counts(
        self,
    ) -> None:
        board = Lattice3D(
            3,
            3,
            3,
        )

        self.assertEqual(
            len(board.points),
            64,
        )

        self.assertEqual(
            len(board.faces),
            108,
        )

        self.assertEqual(
            len(board.cubes),
            27,
        )

        self.assertEqual(
            len(
                board.available_faces()
            ),
            108,
        )

class TestRectangularLattice(unittest.TestCase):

    def test_rectangular_board_counts(self) -> None:
        board = Lattice3D(2, 3, 1)

        self.assertEqual(
            len(board.points),
            (2 + 1) * (3 + 1) * (1 + 1),
        )

        self.assertEqual(
            len(board.edges),
            board.expected_edge_count,
        )

        self.assertEqual(
            len(board.faces),
            board.expected_face_count,
        )

        self.assertEqual(
            len(board.cubes),
            2 * 3 * 1,
        )

    def test_zero_dimension_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            Lattice3D(2, 0, 2)

    def test_non_integer_dimension_is_rejected(self) -> None:
        with self.assertRaises(TypeError):
            Lattice3D(2, 2.5, 2)  # type: ignore[arg-type]


# ----------------------------------------------------------------------
# Stage 2 projection tests
# ----------------------------------------------------------------------

class TestCameraRotations(unittest.TestCase):

    def assert_point_almost_equal(
        self,
        actual: Tuple[float, float, float],
        expected: Tuple[float, float, float],
        places: int = 7,
    ) -> None:
        for actual_value, expected_value in zip(
            actual,
            expected,
        ):
            self.assertAlmostEqual(
                actual_value,
                expected_value,
                places=places,
            )

    def test_zero_rotation_does_not_change_point(self) -> None:
        camera = Camera3D(
            rotation_x=0.0,
            rotation_y=0.0,
            rotation_z=0.0,
        )

        rotated = camera.rotate_point(
            (2.0, 3.0, 4.0)
        )

        self.assert_point_almost_equal(
            rotated,
            (2.0, 3.0, 4.0),
        )

    def test_x_rotation_by_90_degrees(self) -> None:
        rotated = Camera3D._rotate_x(
            0.0,
            1.0,
            0.0,
            90.0,
        )

        self.assert_point_almost_equal(
            rotated,
            (0.0, 0.0, 1.0),
        )

    def test_y_rotation_by_90_degrees(self) -> None:
        rotated = Camera3D._rotate_y(
            1.0,
            0.0,
            0.0,
            90.0,
        )

        self.assert_point_almost_equal(
            rotated,
            (0.0, 0.0, -1.0),
        )

    def test_z_rotation_by_90_degrees(self) -> None:
        rotated = Camera3D._rotate_z(
            1.0,
            0.0,
            0.0,
            90.0,
        )

        self.assert_point_almost_equal(
            rotated,
            (0.0, 1.0, 0.0),
        )

    def test_rotation_preserves_distance_from_origin(self) -> None:
        camera = Camera3D(
            rotation_x=-25.0,
            rotation_y=35.0,
            rotation_z=10.0,
        )

        original = (1.5, -2.0, 0.75)
        rotated = camera.rotate_point(original)

        original_length = math.sqrt(
            sum(value ** 2 for value in original)
        )
        rotated_length = math.sqrt(
            sum(value ** 2 for value in rotated)
        )

        self.assertAlmostEqual(
            original_length,
            rotated_length,
            places=7,
        )


class TestProjection(unittest.TestCase):

    def test_lattice_centre_is_moved_to_origin(self) -> None:
        centred = Camera3D.centre_lattice_point(
            point=(1, 1, 1),
            x_cells=2,
            y_cells=2,
            z_cells=2,
        )

        self.assertEqual(
            centred,
            (0.0, 0.0, 0.0),
        )

    def test_centre_projects_to_canvas_centre(self) -> None:
        camera = Camera3D(
            rotation_x=0.0,
            rotation_y=0.0,
            rotation_z=0.0,
            zoom=100.0,
            perspective=0.0,
        )

        projected = camera.project(
            point=(1, 1, 1),
            board_dimensions=(2, 2, 2),
            canvas_width=800,
            canvas_height=600,
        )

        self.assertAlmostEqual(
            projected.screen_x,
            400.0,
        )
        self.assertAlmostEqual(
            projected.screen_y,
            300.0,
        )
        self.assertAlmostEqual(
            projected.depth,
            0.0,
        )

    def test_x_coordinate_moves_point_right(self) -> None:
        camera = Camera3D(
            rotation_x=0.0,
            rotation_y=0.0,
            rotation_z=0.0,
            zoom=100.0,
            perspective=0.0,
        )

        projected = camera.project(
            point=(2, 1, 1),
            board_dimensions=(2, 2, 2),
            canvas_width=800,
            canvas_height=600,
        )

        self.assertAlmostEqual(
            projected.screen_x,
            500.0,
        )
        self.assertAlmostEqual(
            projected.screen_y,
            300.0,
        )

    def test_y_coordinate_moves_point_up(self) -> None:
        camera = Camera3D(
            rotation_x=0.0,
            rotation_y=0.0,
            rotation_z=0.0,
            zoom=100.0,
            perspective=0.0,
        )

        projected = camera.project(
            point=(1, 2, 1),
            board_dimensions=(2, 2, 2),
            canvas_width=800,
            canvas_height=600,
        )

        self.assertAlmostEqual(
            projected.screen_x,
            400.0,
        )
        self.assertAlmostEqual(
            projected.screen_y,
            200.0,
        )

    def test_canvas_resize_changes_screen_centre(self) -> None:
        camera = Camera3D(
            rotation_x=0.0,
            rotation_y=0.0,
            rotation_z=0.0,
            zoom=100.0,
            perspective=0.0,
        )

        first = camera.project(
            point=(1, 1, 1),
            board_dimensions=(2, 2, 2),
            canvas_width=800,
            canvas_height=600,
        )

        second = camera.project(
            point=(1, 1, 1),
            board_dimensions=(2, 2, 2),
            canvas_width=1000,
            canvas_height=800,
        )

        self.assertEqual(
            (first.screen_x, first.screen_y),
            (400.0, 300.0),
        )

        self.assertEqual(
            (second.screen_x, second.screen_y),
            (500.0, 400.0),
        )

    def test_all_standard_board_projections_are_finite(self) -> None:
        board = Lattice3D(2, 2, 2)
        camera = Camera3D()

        for point in board.points:
            projected = camera.project(
                point=point,
                board_dimensions=(2, 2, 2),
                canvas_width=800,
                canvas_height=600,
            )

            self.assertTrue(
                math.isfinite(projected.screen_x)
            )
            self.assertTrue(
                math.isfinite(projected.screen_y)
            )
            self.assertTrue(
                math.isfinite(projected.depth)
            )

    def test_projected_points_do_not_all_overlap(self) -> None:
        board = Lattice3D(2, 2, 2)
        camera = Camera3D()

        projected_positions = {
            (
                round(
                    camera.project(
                        point,
                        (2, 2, 2),
                        800,
                        600,
                    ).screen_x,
                    5,
                ),
                round(
                    camera.project(
                        point,
                        (2, 2, 2),
                        800,
                        600,
                    ).screen_y,
                    5,
                ),
            )
            for point in board.points
        }

        self.assertGreater(
            len(projected_positions),
            20,
        )


class TestCameraControls(unittest.TestCase):

    def test_positive_angle_is_normalised(
        self,
    ) -> None:
        self.assertAlmostEqual(
            Camera3D.normalize_angle(370.0),
            10.0,
        )

    def test_negative_angle_is_normalised(
        self,
    ) -> None:
        self.assertAlmostEqual(
            Camera3D.normalize_angle(-190.0),
            170.0,
        )

    def test_half_turn_uses_negative_boundary(
        self,
    ) -> None:
        self.assertAlmostEqual(
            Camera3D.normalize_angle(180.0),
            -180.0,
        )

    def test_left_drag_changes_x_and_y_rotation(
        self,
    ) -> None:
        camera = Camera3D(
            rotation_x=0.0,
            rotation_y=0.0,
            rotation_z=12.0,
        )

        result = camera.orbit(
            delta_x=20.0,
            delta_y=-10.0,
            sensitivity=0.5,
        )

        self.assertEqual(
            result,
            (-5.0, 10.0, 12.0),
        )

    def test_left_drag_normalises_angles(
        self,
    ) -> None:
        camera = Camera3D(
            rotation_x=175.0,
            rotation_y=175.0,
        )

        camera.orbit(
            20.0,
            20.0,
            sensitivity=1.0,
        )

        self.assertEqual(
            camera.rotation_x,
            -165.0,
        )
        self.assertEqual(
            camera.rotation_y,
            -165.0,
        )

    def test_right_drag_changes_only_z(
        self,
    ) -> None:
        camera = Camera3D(
            rotation_x=-25.0,
            rotation_y=35.0,
            rotation_z=10.0,
        )

        camera.roll(
            delta_x=30.0,
            sensitivity=0.5,
        )

        self.assertEqual(
            camera.rotation,
            (-25.0, 35.0, 25.0),
        )

    def test_positive_wheel_zooms_in(
        self,
    ) -> None:
        camera = Camera3D(zoom=100.0)

        self.assertAlmostEqual(
            camera.zoom_by_steps(1.0),
            110.0,
        )

    def test_negative_wheel_zooms_out(
        self,
    ) -> None:
        camera = Camera3D(zoom=110.0)

        self.assertAlmostEqual(
            camera.zoom_by_steps(-1.0),
            100.0,
        )

    def test_zoom_has_lower_limit(
        self,
    ) -> None:
        camera = Camera3D(zoom=100.0)
        camera.zoom_by_steps(-100.0)

        self.assertEqual(
            camera.zoom,
            Camera3D.MIN_ZOOM,
        )

    def test_zoom_has_upper_limit(
        self,
    ) -> None:
        camera = Camera3D(zoom=100.0)
        camera.zoom_by_steps(100.0)

        self.assertEqual(
            camera.zoom,
            Camera3D.MAX_ZOOM,
        )

    def test_reset_restores_default_camera(
        self,
    ) -> None:
        camera = Camera3D(
            10.0,
            20.0,
            30.0,
            zoom=200.0,
        )

        camera.reset()

        self.assertEqual(
            camera.rotation,
            (
                Camera3D.DEFAULT_ROTATION_X,
                Camera3D.DEFAULT_ROTATION_Y,
                Camera3D.DEFAULT_ROTATION_Z,
            ),
        )

        self.assertEqual(
            camera.zoom,
            Camera3D.DEFAULT_ZOOM,
        )

        self.assertEqual(
            camera.perspective,
            Camera3D.DEFAULT_PERSPECTIVE,
        )

    def test_snap_to_x_axis(
        self,
    ) -> None:
        camera = Camera3D()

        self.assertEqual(
            camera.snap_to_axis("x"),
            (0.0, 90.0, 0.0),
        )

    def test_snap_to_y_axis(
        self,
    ) -> None:
        camera = Camera3D()

        self.assertEqual(
            camera.snap_to_axis("Y"),
            (-90.0, 0.0, 0.0),
        )

    def test_snap_to_z_axis(
        self,
    ) -> None:
        camera = Camera3D()

        self.assertEqual(
            camera.snap_to_axis("z"),
            (0.0, 0.0, 0.0),
        )

    def test_unknown_axis_is_rejected(
        self,
    ) -> None:
        camera = Camera3D()

        with self.assertRaises(ValueError):
            camera.snap_to_axis("Q")

    def test_windows_wheel_delta(
        self,
    ) -> None:
        self.assertEqual(
            Camera3D.wheel_steps_from_values(
                delta=240
            ),
            2.0,
        )

    def test_small_macos_wheel_delta(
        self,
    ) -> None:
        self.assertEqual(
            Camera3D.wheel_steps_from_values(
                delta=-1
            ),
            -1.0,
        )

    def test_linux_wheel_buttons(
        self,
    ) -> None:
        self.assertEqual(
            Camera3D.wheel_steps_from_values(
                button_number=4
            ),
            1.0,
        )

        self.assertEqual(
            Camera3D.wheel_steps_from_values(
                button_number=5
            ),
            -1.0,
        )



class TestEdgePickingGeometry(unittest.TestCase):
    """
    Stage 4 tests for point-to-segment distance calculations.
    """

    def test_point_on_segment_has_zero_distance(
        self,
    ) -> None:
        distance, position = (
            distance_to_line_segment(
                point_x=5.0,
                point_y=0.0,
                start_x=0.0,
                start_y=0.0,
                end_x=10.0,
                end_y=0.0,
            )
        )

        self.assertAlmostEqual(
            distance,
            0.0,
        )

        self.assertAlmostEqual(
            position,
            0.5,
        )

    def test_distance_to_horizontal_segment(
        self,
    ) -> None:
        distance, position = (
            distance_to_line_segment(
                point_x=5.0,
                point_y=4.0,
                start_x=0.0,
                start_y=0.0,
                end_x=10.0,
                end_y=0.0,
            )
        )

        self.assertAlmostEqual(
            distance,
            4.0,
        )

        self.assertAlmostEqual(
            position,
            0.5,
        )

    def test_distance_to_vertical_segment(
        self,
    ) -> None:
        distance, position = (
            distance_to_line_segment(
                point_x=7.0,
                point_y=5.0,
                start_x=3.0,
                start_y=0.0,
                end_x=3.0,
                end_y=10.0,
            )
        )

        self.assertAlmostEqual(
            distance,
            4.0,
        )

        self.assertAlmostEqual(
            position,
            0.5,
        )

    def test_point_before_segment_uses_start(
        self,
    ) -> None:
        distance, position = (
            distance_to_line_segment(
                point_x=-3.0,
                point_y=4.0,
                start_x=0.0,
                start_y=0.0,
                end_x=10.0,
                end_y=0.0,
            )
        )

        self.assertAlmostEqual(
            distance,
            5.0,
        )

        self.assertAlmostEqual(
            position,
            0.0,
        )

    def test_point_after_segment_uses_end(
        self,
    ) -> None:
        distance, position = (
            distance_to_line_segment(
                point_x=13.0,
                point_y=4.0,
                start_x=0.0,
                start_y=0.0,
                end_x=10.0,
                end_y=0.0,
            )
        )

        self.assertAlmostEqual(
            distance,
            5.0,
        )

        self.assertAlmostEqual(
            position,
            1.0,
        )

    def test_zero_length_segment_is_safe(
        self,
    ) -> None:
        distance, position = (
            distance_to_line_segment(
                point_x=3.0,
                point_y=4.0,
                start_x=0.0,
                start_y=0.0,
                end_x=0.0,
                end_y=0.0,
            )
        )

        self.assertAlmostEqual(
            distance,
            5.0,
        )

        self.assertAlmostEqual(
            position,
            0.0,
        )

    def test_diagonal_segment_distance(
        self,
    ) -> None:
        distance, position = (
            distance_to_line_segment(
                point_x=5.0,
                point_y=5.0,
                start_x=0.0,
                start_y=0.0,
                end_x=10.0,
                end_y=10.0,
            )
        )

        self.assertAlmostEqual(
            distance,
            0.0,
        )

        self.assertAlmostEqual(
            position,
            0.5,
        )

    def test_position_is_clamped_to_segment(
        self,
    ) -> None:
        _, before_position = (
            distance_to_line_segment(
                point_x=-100.0,
                point_y=0.0,
                start_x=0.0,
                start_y=0.0,
                end_x=10.0,
                end_y=0.0,
            )
        )

        _, after_position = (
            distance_to_line_segment(
                point_x=100.0,
                point_y=0.0,
                start_x=0.0,
                start_y=0.0,
                end_x=10.0,
                end_y=0.0,
            )
        )

        self.assertEqual(
            before_position,
            0.0,
        )

        self.assertEqual(
            after_position,
            1.0,
        )


class TestStage6BComputerStrategy(
    unittest.TestCase
):
    """
    Tests for the majority-aware Stage 6B computer strategy.
    """

    @staticmethod
    def claim_face_key(
        board: Lattice3D,
        face_key: FaceKey,
        player: str,
    ) -> MoveResult:
        point_a, point_b = (
            board
            .opposite_vertices_for_face(
                face_key
            )
        )

        return board.claim_face(
            point_a,
            point_b,
            player,
        )

    def test_no_move_on_full_board(
        self,
    ) -> None:
        board = Lattice3D(
            1,
            1,
            1,
        )

        for face_key in list(
            board.available_faces()
        ):
            player = (
                "human"
                if len(
                    board.available_faces()
                ) % 2 == 0
                else "computer"
            )

            self.claim_face_key(
                board,
                face_key,
                player,
            )

        self.assertIsNone(
            choose_computer_face(
                board
            )
        )

    def test_computer_never_selects_claimed_face(
        self,
    ) -> None:
        board = Lattice3D(
            1,
            1,
            1,
        )

        claimed_face = next(
            iter(board.faces)
        )

        self.claim_face_key(
            board,
            claimed_face,
            "human",
        )

        selected_face = (
            choose_computer_face(
                board
            )
        )

        self.assertIsNotNone(
            selected_face
        )

        self.assertIn(
            selected_face,
            board.available_faces(),
        )

        self.assertNotEqual(
            selected_face,
            claimed_face,
        )

    def test_computer_secures_cube_with_fourth_face(
        self,
    ) -> None:
        """
        When the computer already owns three faces, any remaining face
        of the cube is a valid scoring move.

        The test must not require one particular remaining face because
        all three remaining faces have equal strategic value.
        """
        board = Lattice3D(
            1,
            1,
            1,
        )

        cube_key = (
            0,
            0,
            0,
        )

        cube = board.cubes[
            cube_key
        ]

        setup_faces = list(
            cube.face_keys[:3]
        )

        for face_key in setup_faces:
            self.claim_face_key(
                board,
                face_key,
                "computer",
            )

        available_before = set(
            board.available_faces()
        )

        selected_face = (
            choose_computer_face(
                board
            )
        )

        self.assertIsNotNone(
            selected_face
        )

        # The selected move must be one of the remaining faces.
        self.assertIn(
            selected_face,
            available_before,
        )

        self.assertIn(
            selected_face,
            cube.face_keys,
        )

        # Apply the selected move and verify the actual strategic result.
        result = self.claim_face_key(
            board,
            selected_face,
            "computer",
        )

        self.assertEqual(
            result.completed_cubes,
            [cube_key],
        )

        self.assertEqual(
            result.cubes_scored,
            1,
        )

        self.assertTrue(
            result.earns_extra_turn
        )

        self.assertEqual(
            board.cube_owner(
                cube_key
            ),
            "computer",
        )

        self.assertEqual(
            board.scores[
                "computer"
            ],
            1,
        )

    def test_computer_responds_to_human_cube_threat(
        self,
    ) -> None:
        """
        When the human owns three faces, every remaining face is an
        immediate human scoring opportunity.

        On a single cube, the computer cannot completely prevent the
        human from eventually taking a fourth face because three faces
        remain and the computer can claim only one. The valid response
        is therefore to claim one of the threatened cube's remaining
        faces.
        """
        board = Lattice3D(
            1,
            1,
            1,
        )

        cube_key = (
            0,
            0,
            0,
        )

        cube = board.cubes[
            cube_key
        ]

        human_faces = list(
            cube.face_keys[:3]
        )

        for face_key in human_faces:
            self.claim_face_key(
                board,
                face_key,
                "human",
            )

        available_before = set(
            board.available_faces()
        )

        self.assertEqual(
            len(available_before),
            3,
        )

        selected_face = (
            choose_computer_face(
                board
            )
        )

        self.assertIsNotNone(
            selected_face
        )

        # Any of the three remaining cube faces is an equivalent
        # response to the immediate human threat.
        self.assertIn(
            selected_face,
            available_before,
        )

        self.assertIn(
            selected_face,
            cube.face_keys,
        )

        result = self.claim_face_key(
            board,
            selected_face,
            "computer",
        )

        # The computer has only one face, so it does not secure the cube.
        self.assertEqual(
            result.cubes_scored,
            0,
        )

        self.assertEqual(
            board.cube_face_counts(
                cube_key
            ),
            {
                "human": 3,
                "computer": 1,
            },
        )

        self.assertIsNone(
            board.cube_owner(
                cube_key
            )
        )

        self.assertTrue(
            board.is_cube_contested(
                cube_key
            )
        )

    def test_computer_prefers_secoring_move_over_block(
        self,
    ) -> None:
        """
        On a two-cube board, a move that immediately secures a computer
        cube has priority over a move that only blocks the human.
        """
        board = Lattice3D(
            2,
            1,
            1,
        )

        left_cube = board.cubes[
            (0, 0, 0)
        ]

        right_cube = board.cubes[
            (1, 0, 0)
        ]

        shared_face = next(
            face_key
            for face_key
            in left_cube.face_keys
            if face_key
            in right_cube.face_keys
        )

        computer_faces = [
            face_key
            for face_key
            in left_cube.face_keys
            if face_key != shared_face
        ][:3]

        for face_key in computer_faces:
            self.claim_face_key(
                board,
                face_key,
                "computer",
            )

        human_faces = [
            face_key
            for face_key
            in right_cube.face_keys
            if (
                face_key != shared_face
                and face_key
                not in computer_faces
            )
        ][:3]

        for face_key in human_faces:
            self.claim_face_key(
                board,
                face_key,
                "human",
            )

        self.assertEqual(
            choose_computer_face(
                board
            ),
            shared_face,
        )

class TestStage5BInstallation(
    unittest.TestCase
):

    def test_computer_turn_is_overridden(
        self,
    ) -> None:
        self.assertIn(
            "_computer_turn",
            DotsAndBoxes3DApp.__dict__,
            (
                "Stage 5B must define its own "
                "face-based _computer_turn()."
            ),
        )

        self.assertIsNot(
            DotsAndBoxes3DApp._computer_turn,
            Stage4DotsAndBoxes3DApp._computer_turn,
        )
        
        
        
    def test_drag_release_is_overridden(
        self,
    ) -> None:
        """
        Stage 5B must not inherit the Stage 4 edge-hover release handler.
        """
        self.assertIn(
            "_on_drag_release",
            DotsAndBoxes3DApp.__dict__,
            (
                "Stage 5B must define its own "
                "vertex-based _on_drag_release()."
            ),
        )

        self.assertIsNot(
            DotsAndBoxes3DApp._on_drag_release,
            Stage4DotsAndBoxes3DApp._on_drag_release,
        )        
        
        
class TestStage6BInstallation(
    unittest.TestCase
):
    """
    Confirm that Stage 6B overrides the inherited interaction handlers.
    """

    def test_left_drag_is_overridden(
        self,
    ) -> None:
        self.assertIn(
            "_on_left_drag",
            DotsAndBoxes3DApp.__dict__,
        )

        self.assertIsNot(
            DotsAndBoxes3DApp._on_left_drag,
            Stage4DotsAndBoxes3DApp._on_left_drag,
        )

    def test_right_drag_is_overridden(
        self,
    ) -> None:
        self.assertIn(
            "_on_right_drag",
            DotsAndBoxes3DApp.__dict__,
        )

        self.assertIsNot(
            DotsAndBoxes3DApp._on_right_drag,
            Stage4DotsAndBoxes3DApp._on_right_drag,
        )

    def test_game_panel_is_overridden(
        self,
    ) -> None:
        self.assertIn(
            "_update_game_panel",
            DotsAndBoxes3DApp.__dict__,
        )

    def test_computer_turn_remains_overridden(
        self,
    ) -> None:
        self.assertIn(
            "_computer_turn",
            DotsAndBoxes3DApp.__dict__,
        )

        self.assertIsNot(
            DotsAndBoxes3DApp._computer_turn,
            Stage4DotsAndBoxes3DApp._computer_turn,
        )        
 
class TestStage7AVertexGuidance(
    unittest.TestCase
):
    """
    Tests for legal first- and second-vertex guidance.
    """

    @staticmethod
    def create_test_app(
        board: Lattice3D,
    ) -> DotsAndBoxes3DApp:
        """
        Create an application instance without opening Tkinter.

        These tests use model-selection methods only.
        """
        app = (
            DotsAndBoxes3DApp.__new__(
                DotsAndBoxes3DApp
            )
        )

        app.board = board
        app.game_ended = False
        app.current_player = "human"

        app.first_vertex = None
        app.second_vertex = None

        app.valid_second_vertices = set()
        app.hovered_vertex = None

        return app

    def test_all_initial_options_belong_to_available_faces(
        self,
    ) -> None:
        board = Lattice3D(
            2,
            2,
            2,
        )

        app = self.create_test_app(
            board
        )

        expected_vertices = set()

        for face_key in (
            board.available_faces()
        ):
            expected_vertices.update(
                face_key
            )

        self.assertEqual(
            app._selectable_vertices(),
            expected_vertices,
        )

    def test_valid_seconds_define_available_faces(
        self,
    ) -> None:
        board = Lattice3D(
            1,
            1,
            1,
        )

        app = self.create_test_app(
            board
        )

        first_vertex = (
            0,
            0,
            0,
        )

        valid_seconds = (
            app._valid_seconds_for(
                first_vertex
            )
        )

        self.assertEqual(
            valid_seconds,
            {
                (1, 1, 0),
                (1, 0, 1),
                (0, 1, 1),
            },
        )

        for second_vertex in (
            valid_seconds
        ):
            face_key = (
                board
                .face_key_from_opposite_vertices(
                    first_vertex,
                    second_vertex,
                )
            )

            self.assertIn(
                face_key,
                board.available_faces(),
            )

    def test_claimed_face_removes_its_second_vertex_option(
        self,
    ) -> None:
        board = Lattice3D(
            1,
            1,
            1,
        )

        app = self.create_test_app(
            board
        )

        first_vertex = (
            0,
            0,
            0,
        )

        claimed_second = (
            1,
            1,
            0,
        )

        board.claim_face(
            first_vertex,
            claimed_second,
            "human",
        )

        valid_seconds = (
            app._valid_seconds_for(
                first_vertex
            )
        )

        self.assertNotIn(
            claimed_second,
            valid_seconds,
        )

        self.assertEqual(
            valid_seconds,
            {
                (1, 0, 1),
                (0, 1, 1),
            },
        )

    def test_selection_is_disabled_on_computer_turn(
        self,
    ) -> None:
        board = Lattice3D(
            1,
            1,
            1,
        )

        app = self.create_test_app(
            board
        )

        app.current_player = (
            "computer"
        )

        self.assertEqual(
            app._selectable_vertices(),
            set(),
        )

    def test_selection_is_disabled_after_game_ends(
        self,
    ) -> None:
        board = Lattice3D(
            1,
            1,
            1,
        )

        app = self.create_test_app(
            board
        )

        app.game_ended = True

        self.assertEqual(
            app._selectable_vertices(),
            set(),
        )

    def test_after_first_selection_only_valid_seconds_are_selectable(
        self,
    ) -> None:
        board = Lattice3D(
            1,
            1,
            1,
        )

        app = self.create_test_app(
            board
        )

        app.first_vertex = (
            0,
            0,
            0,
        )

        app.valid_second_vertices = (
            app._valid_seconds_for(
                app.first_vertex
            )
        )

        self.assertEqual(
            app._selectable_vertices(),
            app.valid_second_vertices,
        )


class TestStage8AProgressiveScoring(
    unittest.TestCase
):
    """
    Tests for configurable incremental scoring.
    """

    @staticmethod
    def claim_face_key(
        board: Lattice3D,
        face_key: FaceKey,
        player: str,
    ) -> MoveResult:
        point_a, point_b = (
            board
            .opposite_vertices_for_face(
                face_key
            )
        )

        return board.claim_face(
            point_a,
            point_b,
            player,
        )

    def test_default_scoring_table(
        self,
    ) -> None:
        self.assertEqual(
            DEFAULT_SCORING_RULES.cube_values,
            (
                0,
                0,
                0,
                0,
                1,
                2,
                3,
            ),
        )

    def test_first_three_faces_score_zero(
        self,
    ) -> None:
        board = Lattice3D(
            1,
            1,
            1,
        )

        cube = board.cubes[
            (0, 0, 0)
        ]

        for face_key in cube.face_keys[:3]:
            result = self.claim_face_key(
                board,
                face_key,
                "human",
            )

            self.assertEqual(
                result.points_added,
                0,
            )

        self.assertEqual(
            board.scores["human"],
            0,
        )

    def test_fourth_face_adds_one(
        self,
    ) -> None:
        board = Lattice3D(
            1,
            1,
            1,
        )

        cube = board.cubes[
            (0, 0, 0)
        ]

        for face_key in cube.face_keys[:3]:
            self.claim_face_key(
                board,
                face_key,
                "human",
            )

        result = self.claim_face_key(
            board,
            cube.face_keys[3],
            "human",
        )

        self.assertEqual(
            result.points_added,
            1,
        )

        self.assertEqual(
            board.scores["human"],
            1,
        )

    def test_fifth_face_adds_only_increment(
        self,
    ) -> None:
        board = Lattice3D(
            1,
            1,
            1,
        )

        cube = board.cubes[
            (0, 0, 0)
        ]

        for face_key in cube.face_keys[:4]:
            self.claim_face_key(
                board,
                face_key,
                "human",
            )

        result = self.claim_face_key(
            board,
            cube.face_keys[4],
            "human",
        )

        self.assertEqual(
            result.points_added,
            1,
        )

        self.assertEqual(
            board.scores["human"],
            2,
        )

        self.assertEqual(
            board.credited_cube_value(
                (0, 0, 0),
                "human",
            ),
            2,
        )

    def test_sixth_face_adds_only_increment(
        self,
    ) -> None:
        board = Lattice3D(
            1,
            1,
            1,
        )

        cube = board.cubes[
            (0, 0, 0)
        ]

        results = []

        for face_key in cube.face_keys:
            results.append(
                self.claim_face_key(
                    board,
                    face_key,
                    "human",
                )
            )

        self.assertEqual(
            [
                result.points_added
                for result in results
            ],
            [
                0,
                0,
                0,
                1,
                1,
                1,
            ],
        )

        self.assertEqual(
            board.scores["human"],
            3,
        )

    def test_four_two_split_scores_one(
        self,
    ) -> None:
        board = Lattice3D(
            1,
            1,
            1,
        )

        cube = board.cubes[
            (0, 0, 0)
        ]

        for face_key in cube.face_keys[:4]:
            self.claim_face_key(
                board,
                face_key,
                "human",
            )

        for face_key in cube.face_keys[4:]:
            self.claim_face_key(
                board,
                face_key,
                "computer",
            )

        self.assertEqual(
            board.scores,
            {
                "human": 1,
                "computer": 0,
            },
        )

    def test_custom_scoring_table(
        self,
    ) -> None:
        custom_rules = ScoringRules(
            cube_values=(
                0,
                0,
                0,
                0,
                2,
                4,
                7,
            )
        )

        board = Lattice3D(
            1,
            1,
            1,
            scoring_rules=custom_rules,
        )

        cube = board.cubes[
            (0, 0, 0)
        ]

        awarded = []

        for face_key in cube.face_keys:
            result = self.claim_face_key(
                board,
                face_key,
                "human",
            )

            awarded.append(
                result.points_added
            )

        self.assertEqual(
            awarded,
            [
                0,
                0,
                0,
                2,
                2,
                3,
            ],
        )

        self.assertEqual(
            board.scores["human"],
            7,
        )

    def test_extra_turn_can_be_disabled(
        self,
    ) -> None:
        rules = ScoringRules(
            cube_values=(
                0,
                0,
                0,
                0,
                1,
                2,
                3,
            ),
            extra_turn_for_score=False,
        )

        board = Lattice3D(
            1,
            1,
            1,
            scoring_rules=rules,
        )

        cube = board.cubes[
            (0, 0, 0)
        ]

        for face_key in cube.face_keys[:3]:
            self.claim_face_key(
                board,
                face_key,
                "human",
            )

        result = self.claim_face_key(
            board,
            cube.face_keys[3],
            "human",
        )

        self.assertEqual(
            result.points_added,
            1,
        )

        self.assertFalse(
            board.move_earns_extra_turn(
                result
            )
        )

    def test_reset_clears_credited_values(
        self,
    ) -> None:
        board = Lattice3D(
            1,
            1,
            1,
        )

        cube = board.cubes[
            (0, 0, 0)
        ]

        for face_key in cube.face_keys[:5]:
            self.claim_face_key(
                board,
                face_key,
                "human",
            )

        self.assertEqual(
            board.scores["human"],
            2,
        )

        board.reset_game()

        self.assertEqual(
            board.scores,
            {
                "human": 0,
                "computer": 0,
            },
        )

        self.assertEqual(
            board.credited_cube_value(
                (0, 0, 0),
                "human",
            ),
            0,
        )

class TestStage8BInstallation(
    unittest.TestCase
):
    """
    Confirm that Stage 8B is installed in the active face-game class,
    rather than in the lattice model or obsolete edge-game base class.
    """

    def test_badge_methods_are_in_active_app(
        self,
    ) -> None:
        required_methods = (
            "_project_cube_centre",
            "_current_preview_face",
            "_cube_badge_border_colour",
            "_draw_single_cube_badge",
            "_draw_cube_badges",
            "_on_toggle_cube_badges",
        )

        missing = [
            method_name
            for method_name in required_methods
            if method_name
            not in DotsAndBoxes3DApp.__dict__
        ]

        self.assertEqual(
            missing,
            [],
            (
                "Missing Stage 8B methods from "
                f"DotsAndBoxes3DApp: {missing}"
            ),
        )


    def test_badge_hover_methods_are_installed(
        self,
    ) -> None:
        required_methods = (
            "_on_cube_badge_enter",
            "_on_cube_badge_leave",
            "_cube_edge_keys",
            "_draw_hovered_cube_outline",
        )

        missing = [
            method_name
            for method_name in required_methods
            if method_name
            not in DotsAndBoxes3DApp.__dict__
        ]

        self.assertEqual(
            missing,
            [],
            (
                "Missing cube-hover methods: "
                f"{missing}"
            ),
        )

    def test_compact_badge_dimensions(
        self,
    ) -> None:
        self.assertLessEqual(
            DotsAndBoxes3DApp
            .CUBE_BADGE_HALF_WIDTH,
            34,
        )

        self.assertLessEqual(
            DotsAndBoxes3DApp
            .CUBE_BADGE_HALF_HEIGHT,
            18,
        )

    def test_hcu_text_colours_exist(
        self,
    ) -> None:
        required_constants = (
            "CUBE_BADGE_HUMAN_TEXT",
            "CUBE_BADGE_COMPUTER_TEXT",
            "CUBE_BADGE_UNCLAIMED_TEXT",
            "CUBE_BADGE_VALUE_TEXT",
        )

        missing = [
            constant_name
            for constant_name
            in required_constants
            if constant_name
            not in DotsAndBoxes3DApp.__dict__
        ]

        self.assertEqual(
            missing,
            [],
            (
                "Missing badge-text colours: "
                f"{missing}"
            ),
        )


    def test_ui_methods_are_not_in_lattice_model(
        self,
    ) -> None:
        misplaced = [
            method_name
            for method_name in (
                "_project_cube_centre",
                "_current_preview_face",
                "_cube_badge_border_colour",
                "_draw_single_cube_badge",
                "_draw_cube_badges",
            )
            if method_name
            in Lattice3D.__dict__
        ]

        self.assertEqual(
            misplaced,
            [],
            (
                "Application drawing methods remain "
                f"inside Lattice3D: {misplaced}"
            ),
        )

    def test_badge_constants_are_in_active_app(
        self,
    ) -> None:
        """
        Confirm that all current Stage 8B badge constants are installed
        directly in the active face-game application class.

        The original generic CUBE_BADGE_TEXT and
        CUBE_BADGE_MUTED_TEXT constants were replaced by separate
        human, computer, unclaimed and value-text colours.
        """
        required_constants = (
            "CUBE_BADGE_BACKGROUND",

            "CUBE_BADGE_HUMAN_TEXT",
            "CUBE_BADGE_COMPUTER_TEXT",
            "CUBE_BADGE_UNCLAIMED_TEXT",
            "CUBE_BADGE_VALUE_TEXT",
            "CUBE_BADGE_PREVIEW_TEXT",

            "CUBE_BADGE_OPEN_BORDER",
            "CUBE_BADGE_CONTESTED_BORDER",
            "CUBE_BADGE_TIED_BORDER",
            "CUBE_BADGE_HUMAN_BORDER",
            "CUBE_BADGE_COMPUTER_BORDER",
            "CUBE_BADGE_PREVIEW_BORDER",

            "CUBE_BADGE_HALF_WIDTH",
            "CUBE_BADGE_HALF_HEIGHT",

            "CUBE_BADGE_FONT",
            "CUBE_BADGE_VALUE_FONT",

            "CUBE_HOVER_EDGE_COLOUR",
            "CUBE_HOVER_EDGE_OUTLINE",
        )

        missing_constants = [
            constant_name
            for constant_name
            in required_constants
            if constant_name
            not in DotsAndBoxes3DApp.__dict__
        ]

        self.assertEqual(
            missing_constants,
            [],
            (
                "Missing current Stage 8B constants from "
                f"DotsAndBoxes3DApp: {missing_constants}"
            ),
        )

    def test_badge_uses_separate_text_colours(
        self,
    ) -> None:
        """
        The current badge design uses separate colours for Human,
        Computer, Unclaimed and point-value text rather than one generic
        text colour.
        """
        self.assertIn(
            "CUBE_BADGE_HUMAN_TEXT",
            DotsAndBoxes3DApp.__dict__,
        )

        self.assertIn(
            "CUBE_BADGE_COMPUTER_TEXT",
            DotsAndBoxes3DApp.__dict__,
        )

        self.assertIn(
            "CUBE_BADGE_UNCLAIMED_TEXT",
            DotsAndBoxes3DApp.__dict__,
        )

        self.assertIn(
            "CUBE_BADGE_VALUE_TEXT",
            DotsAndBoxes3DApp.__dict__,
        )


    def test_constructor_installs_badge_state(
        self,
    ) -> None:
        source_names = (
            DotsAndBoxes3DApp
            .__init__
            .__code__
            .co_names
        )

        self.assertIn(
            "show_cube_badges",
            source_names,
            (
                "DotsAndBoxes3DApp.__init__ must "
                "initialise show_cube_badges."
            ),
        )


class TestStage8CResponsiveLayout(
    unittest.TestCase
):
    """
    Tests for board-specific zoom and responsive-layout installation.
    """

    @staticmethod
    def create_app_without_tk(
        board: Lattice3D,
    ) -> DotsAndBoxes3DApp:
        app = (
            DotsAndBoxes3DApp
            .__new__(
                DotsAndBoxes3DApp
            )
        )

        app.board = board

        return app

    def test_quick_board_zoom(
        self,
    ) -> None:
        app = (
            self.create_app_without_tk(
                Lattice3D(
                    2,
                    2,
                    2,
                )
            )
        )

        self.assertEqual(
            app._initial_zoom_for_board(),
            app.QUICK_BOARD_ZOOM,
        )

    def test_standard_board_zoom(
        self,
    ) -> None:
        app = (
            self.create_app_without_tk(
                Lattice3D(
                    3,
                    3,
                    3,
                )
            )
        )

        self.assertEqual(
            app._initial_zoom_for_board(),
            app.STANDARD_BOARD_ZOOM,
        )

    def test_large_board_zoom(
        self,
    ) -> None:
        app = (
            self.create_app_without_tk(
                Lattice3D(
                    4,
                    4,
                    4,
                )
            )
        )

        self.assertEqual(
            app._initial_zoom_for_board(),
            app.LARGE_BOARD_ZOOM,
        )

    def test_responsive_methods_installed(
        self,
    ) -> None:
        required_methods = (
            "_initial_zoom_for_board",
            "_on_side_panel_configure",
            "_on_side_canvas_configure",
            "_bind_side_panel_wheel",
            "_unbind_side_panel_wheel",
            "_on_side_panel_wheel",
            "zoom_in",
            "zoom_out",
            "_build_camera_buttons",
        )

        missing = [
            method_name
            for method_name in required_methods
            if method_name
            not in DotsAndBoxes3DApp.__dict__
        ]

        self.assertEqual(
            missing,
            [],
            (
                "Missing Stage 8C methods: "
                f"{missing}"
            ),
        )

    def test_side_panel_width_is_reasonable(
        self,
    ) -> None:
        self.assertGreaterEqual(
            DotsAndBoxes3DApp
            .SIDE_PANEL_WIDTH,
            300,
        )

        self.assertLessEqual(
            DotsAndBoxes3DApp
            .SIDE_PANEL_WIDTH,
            380,
        )


class TestStage8DBoardSelection(
    unittest.TestCase
):
    """
    Tests for Quick and Standard game selection and controls.
    """

    @staticmethod
    def create_app_without_tk(
        dimensions: Tuple[
            int,
            int,
            int,
        ] = (
            2,
            2,
            2,
        ),
    ) -> DotsAndBoxes3DApp:
        app = (
            DotsAndBoxes3DApp
            .__new__(
                DotsAndBoxes3DApp
            )
        )

        app.board = Lattice3D(
            *dimensions
        )

        app.game_ended = False

        return app

    def test_quick_board_constants(
        self,
    ) -> None:
        self.assertEqual(
            DotsAndBoxes3DApp
            .QUICK_BOARD_SIZE,
            (
                2,
                2,
                2,
            ),
        )

    def test_standard_board_constants(
        self,
    ) -> None:
        self.assertEqual(
            DotsAndBoxes3DApp
            .STANDARD_BOARD_SIZE,
            (
                3,
                3,
                3,
            ),
        )

    def test_quick_board_description(
        self,
    ) -> None:
        app = (
            self.create_app_without_tk()
        )

        description = (
            app._board_description(
                app.QUICK_BOARD_SIZE
            )
        )

        self.assertIn(
            "8 cubes",
            description,
        )

        self.assertIn(
            "36 faces",
            description,
        )

        self.assertIn(
            "27 vertices",
            description,
        )

    def test_standard_board_description(
        self,
    ) -> None:
        app = (
            self.create_app_without_tk()
        )

        description = (
            app._board_description(
                app.STANDARD_BOARD_SIZE
            )
        )

        self.assertIn(
            "27 cubes",
            description,
        )

        self.assertIn(
            "108 faces",
            description,
        )

        self.assertIn(
            "64 vertices",
            description,
        )

    def test_quick_board_shows_badges_by_default(
        self,
    ) -> None:
        app = (
            self.create_app_without_tk()
        )

        self.assertTrue(
            app._default_badge_visibility_for_board(
                app.QUICK_BOARD_SIZE
            )
        )

    def test_standard_board_hides_badges_by_default(
        self,
    ) -> None:
        app = (
            self.create_app_without_tk()
        )

        self.assertFalse(
            app._default_badge_visibility_for_board(
                app.STANDARD_BOARD_SIZE
            )
        )

    def test_board_selection_methods_installed(
        self,
    ) -> None:
        required_methods = (
            "_board_size_name",
            "_current_board_dimensions",
            "_default_badge_visibility_for_board",
            "_board_description",
            "_build_board_size_controls",
            "_update_board_size_controls",
            "_cancel_pending_callbacks",
            "_reset_interface_state_for_new_board",
            "change_board_size",
            "start_quick_game",
            "start_standard_game",
            "_on_quick_game_key",
            "_on_standard_game_key",
            "_build_game_buttons",
            "_update_new_game_buttons",
        )

        missing = [
            method_name
            for method_name in required_methods
            if method_name
            not in DotsAndBoxes3DApp.__dict__
        ]

        self.assertEqual(
            missing,
            [],
            (
                "Missing Stage 8D methods: "
                f"{missing}"
            ),
        )

    def test_active_side_panel_builds_board_size_controls(
        self,
    ) -> None:
        referenced_names = (
            DotsAndBoxes3DApp
            ._build_side_panel
            .__code__
            .co_names
        )

        self.assertIn(
            "_build_board_size_controls",
            referenced_names,
        )

    def test_active_side_panel_builds_game_buttons(
        self,
    ) -> None:
        referenced_names = (
            DotsAndBoxes3DApp
            ._build_side_panel
            .__code__
            .co_names
        )

        self.assertIn(
            "_build_game_buttons",
            referenced_names,
        )

    def test_active_side_panel_builds_camera_buttons(
        self,
    ) -> None:
        referenced_names = (
            DotsAndBoxes3DApp
            ._build_side_panel
            .__code__
            .co_names
        )

        self.assertIn(
            "_build_camera_buttons",
            referenced_names,
        )

    def test_active_event_binding_includes_board_shortcuts(
        self,
    ) -> None:
        referenced_names = (
            DotsAndBoxes3DApp
            ._bind_events
            .__code__
            .co_names
        )

        self.assertIn(
            "_on_quick_game_key",
            referenced_names,
        )

        self.assertIn(
            "_on_standard_game_key",
            referenced_names,
        )

    def test_new_game_button_builder_installed(
        self,
    ) -> None:
        self.assertIn(
            "_build_game_buttons",
            DotsAndBoxes3DApp.__dict__,
        )

        self.assertIn(
            "_update_new_game_buttons",
            DotsAndBoxes3DApp.__dict__,
        )

    def test_change_board_size_rebuilds_state(
        self,
    ) -> None:
        referenced_names = (
            DotsAndBoxes3DApp
            .change_board_size
            .__code__
            .co_names
        )

        self.assertIn(
            "_reset_interface_state_for_new_board",
            referenced_names,
        )

        self.assertIn(
            "_initial_zoom_for_board",
            referenced_names,
        )

        self.assertIn(
            "_update_new_game_buttons",
            referenced_names,
        )

    def test_new_game_restarts_current_dimensions(
        self,
    ) -> None:
        referenced_names = (
            DotsAndBoxes3DApp
            .new_game
            .__code__
            .co_names
        )

        self.assertIn(
            "_current_board_dimensions",
            referenced_names,
        )

        self.assertIn(
            "change_board_size",
            referenced_names,
        )


# ----------------------------------------------------------------------
# Manual test report
# ----------------------------------------------------------------------

def run_manual_checks() -> None:
    """
    Run the Stage 1 to Stage 4 manual validation checks.
    """
    print("\n" + "=" * 60)
    print("STAGE 8D MANUAL VALIDATION")
    print("=" * 60)

    board = Lattice3D(2, 2, 2)

    print(board.summary())

    # --------------------------------------------------------------
    # Structural checks
    # --------------------------------------------------------------

    structural_checks = [
        (
            "Point count",
            len(board.points) == 27,
        ),
        (
            "Edge count",
            len(board.edges) == 54,
        ),
        (
            "Face count",
            len(board.faces) == 36,
        ),
        (
            "Cube count",
            len(board.cubes) == 8,
        ),
        (
            "Every edge joins adjacent points",
            all(
                points_are_adjacent(*edge.key)
                for edge in board.edges.values()
            ),
        ),
        (
            "Every face contains four edges",
            all(
                len(face.edge_keys) == 4
                for face in board.faces.values()
            ),
        ),
        (
            "Every cube contains six faces",
            all(
                len(cube.face_keys) == 6
                for cube in board.cubes.values()
            ),
        ),
    ]

    print("\nStructural validation:")

    for description, passed in structural_checks:
        status = "PASS" if passed else "FAIL"
        print(f"  [{status}] {description}")

        if not passed:
            raise AssertionError(
                f"Structural check failed: {description}"
            )

    # --------------------------------------------------------------
    # Projection checks
    # --------------------------------------------------------------

    camera = Camera3D()

    projected_centre = camera.project(
        point=(1, 1, 1),
        board_dimensions=(2, 2, 2),
        canvas_width=800,
        canvas_height=600,
    )

    projection_checks = [
        (
            "Centre point has finite screen position",
            math.isfinite(
                projected_centre.screen_x
            )
            and math.isfinite(
                projected_centre.screen_y
            ),
        ),
        (
            "Centre point projects to Canvas centre",
            abs(
                projected_centre.screen_x - 400.0
            ) < 0.0001
            and abs(
                projected_centre.screen_y - 300.0
            ) < 0.0001,
        ),
    ]

    print("\nProjection validation:")

    for description, passed in projection_checks:
        status = "PASS" if passed else "FAIL"
        print(f"  [{status}] {description}")

        if not passed:
            raise AssertionError(
                f"Projection check failed: {description}"
            )

    # --------------------------------------------------------------
    # Camera checks
    # --------------------------------------------------------------

    camera = Camera3D()
    original_rotation = camera.rotation

    camera.orbit(
        delta_x=20.0,
        delta_y=-10.0,
    )

    orbit_changed = (
        camera.rotation_x
        != original_rotation[0]
        and camera.rotation_y
        != original_rotation[1]
    )

    z_before_roll = camera.rotation_z

    camera.roll(
        delta_x=20.0
    )

    roll_changed = (
        camera.rotation_z
        != z_before_roll
    )

    camera.set_zoom(
        Camera3D.MAX_ZOOM + 1000.0
    )

    upper_zoom_clamped = (
        camera.zoom == Camera3D.MAX_ZOOM
    )

    camera.set_zoom(
        Camera3D.MIN_ZOOM - 1000.0
    )

    lower_zoom_clamped = (
        camera.zoom == Camera3D.MIN_ZOOM
    )

    camera.reset()

    reset_correct = (
        camera.rotation
        == (
            Camera3D.DEFAULT_ROTATION_X,
            Camera3D.DEFAULT_ROTATION_Y,
            Camera3D.DEFAULT_ROTATION_Z,
        )
        and camera.zoom
        == Camera3D.DEFAULT_ZOOM
    )

    camera_checks = [
        (
            "Orbit changes X and Y rotation",
            orbit_changed,
        ),
        (
            "Roll changes Z rotation",
            roll_changed,
        ),
        (
            "Upper zoom limit is enforced",
            upper_zoom_clamped,
        ),
        (
            "Lower zoom limit is enforced",
            lower_zoom_clamped,
        ),
        (
            "Reset restores camera defaults",
            reset_correct,
        ),
    ]

    print("\nInteractive-camera validation:")

    for description, passed in camera_checks:
        status = "PASS" if passed else "FAIL"
        print(f"  [{status}] {description}")

        if not passed:
            raise AssertionError(
                f"Camera check failed: {description}"
            )

    # --------------------------------------------------------------
    # Stage 4 geometry checks
    # --------------------------------------------------------------

    middle_distance, middle_position = (
        distance_to_line_segment(
            point_x=5.0,
            point_y=4.0,
            start_x=0.0,
            start_y=0.0,
            end_x=10.0,
            end_y=0.0,
        )
    )

    before_distance, before_position = (
        distance_to_line_segment(
            point_x=-3.0,
            point_y=4.0,
            start_x=0.0,
            start_y=0.0,
            end_x=10.0,
            end_y=0.0,
        )
    )

    zero_distance, zero_position = (
        distance_to_line_segment(
            point_x=3.0,
            point_y=4.0,
            start_x=0.0,
            start_y=0.0,
            end_x=0.0,
            end_y=0.0,
        )
    )

    edge_picking_checks = [
        (
            "Middle-point distance is correct",
            abs(middle_distance - 4.0)
            < 0.0001,
        ),
        (
            "Middle-point position is correct",
            abs(middle_position - 0.5)
            < 0.0001,
        ),
        (
            "Point before segment uses start",
            abs(before_distance - 5.0)
            < 0.0001
            and before_position == 0.0,
        ),
        (
            "Zero-length segment is safe",
            abs(zero_distance - 5.0)
            < 0.0001
            and zero_position == 0.0,
        ),
        (
            "Edge candidate structure is available",
            EdgeCandidate(
                edge_key=canonical_edge(
                    (0, 0, 0),
                    (1, 0, 0),
                ),
                distance=2.0,
                depth=-0.5,
                segment_position=0.5,
            ).distance == 2.0,
        ),
    ]

    print("\nEdge-picking validation:")

    for description, passed in edge_picking_checks:
        status = "PASS" if passed else "FAIL"
        print(f"  [{status}] {description}")

        if not passed:
            raise AssertionError(
                f"Edge-picking check failed: {description}"
            )


    majority_board = Lattice3D(
        1,
        1,
        1,
    )

    majority_cube = majority_board.cubes[
        (0, 0, 0)
    ]

    majority_results = []

    for face_key in (
        majority_cube.face_keys[:4]
    ):
        point_a, point_b = (
            majority_board
            .opposite_vertices_for_face(
                face_key
            )
        )

        majority_results.append(
            majority_board.claim_face(
                point_a,
                point_b,
                "human",
            )
        )

    majority_checks = [
        (
            "First three faces do not score",
            all(
                result.cubes_scored == 0
                for result
                in majority_results[:3]
            ),
        ),
        (
            "Fourth face secures cube",
            majority_results[-1].cubes_scored
            == 1,
        ),
        (
            "Secured cube belongs to human",
            majority_board.cube_owner(
                (0, 0, 0)
            ) == "human",
        ),
        (
            "Human cube score is one",
            majority_board.scores["human"]
            == 1,
        ),
    ]

    print("\nMajority-scoring validation:")

    for description, passed in majority_checks:
        status = (
            "PASS"
            if passed
            else "FAIL"
        )

        print(
            f"  [{status}] {description}"
        )

        if not passed:
            raise AssertionError(
                "Majority-scoring check failed: "
                f"{description}"
            )


    total_checks = (
        len(structural_checks)
        + len(projection_checks)
        + len(camera_checks)
        + len(edge_picking_checks)
        + len(majority_checks)
    )




    print(
        f"\nAll {total_checks} manual checks passed."
    )

    print("Stage 8D completed successfully.")


# ----------------------------------------------------------------------
# Program entry point
# ----------------------------------------------------------------------

# ----------------------------------------------------------------------
# Stage 2 program entry point
# ----------------------------------------------------------------------

def run_tests() -> bool:
    """
    Run all Stage 1 and Stage 2 tests.

    Return True only if every test passes.
    """
    test_suite = unittest.defaultTestLoader.loadTestsFromModule(
        __import__(__name__)
    )

    test_result = unittest.TextTestRunner(
        verbosity=2
    ).run(test_suite)

    return test_result.wasSuccessful()


def launch_game(
    x_cells: int = 2,
    y_cells: int = 2,
    z_cells: int = 2,
) -> None:
    """
    Launch a game using the requested lattice dimensions.

    Current default:
        2 × 2 × 2 = 8 cubes, 36 claimable faces

    Future standard game:
        3 × 3 × 3 = 27 cubes, 108 claimable faces
    """
    board = Lattice3D(
        x_cells=x_cells,
        y_cells=y_cells,
        z_cells=z_cells,
        scoring_rules=(
            DEFAULT_SCORING_RULES
        ),
    )

    root = tk.Tk()

    DotsAndBoxes3DApp(
        root=root,
        board=board,
    )

    root.mainloop()


if __name__ == "__main__":
    tests_passed = run_tests()

    if not tests_passed:
        raise SystemExit(1)

    run_manual_checks()
    launch_game()
