"""
BATTLEZONE CLONE
================
Stage 3: First-Person Driving

Features
--------
- Vector3 mathematics
- 3D rotation and perspective projection
- Near-plane line clipping
- Reusable wireframe models
- Stationary 3D world
- PlayerTank class
- First-person camera
- Forward and reverse movement
- Left and right steering
- Delta-time movement
- Keyboard-state handling
- Tkinter vector renderer
- Stage 3 automated tests

Controls
--------
W or Up Arrow       Drive forward
S or Down Arrow     Reverse
A or Left Arrow     Turn left
D or Right Arrow    Turn right
R                   Reset player
Escape              Quit
"""

import math
import time
import tkinter as tk
import random

from dataclasses import dataclass, field


# ============================================================
# CONSTANTS
# ============================================================

EPSILON = 1e-9

SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 700

BACKGROUND_COLOUR = "black"
VECTOR_COLOUR = "#00ff55"
DIM_VECTOR_COLOUR = "#007733"
TEXT_COLOUR = "#00ff55"

DEFAULT_FOCAL_LENGTH = 650.0
DEFAULT_NEAR_PLANE = 0.1

TARGET_FRAME_TIME_MS = 16
MAX_DELTA_TIME = 0.05

PLAYER_EYE_HEIGHT = 1.4
PLAYER_MOVE_SPEED = 7.0
PLAYER_REVERSE_SPEED = 4.0
PLAYER_TURN_SPEED = 90.0

# ============================================================
# STAGE 4 TERRAIN CONSTANTS
# ============================================================

GROUND_Y = 0.0

GRID_HALF_WIDTH = 60.0
GRID_NEAR_Z = -20.0
GRID_FAR_Z = 140.0
GRID_SPACING = 5.0
GRID_MAJOR_INTERVAL = 4

MAX_RENDER_DISTANCE = 180.0
FULL_BRIGHT_DISTANCE = 25.0
DIM_DISTANCE = 120.0

MOUNTAIN_DISTANCE = 115.0
MOUNTAIN_SPAN = 190.0
MOUNTAIN_SEGMENTS = 28
MOUNTAIN_MIN_HEIGHT = 4.0
MOUNTAIN_MAX_HEIGHT = 15.0
MOUNTAIN_SEED = 42

# ============================================================
# STAGE 5 WEAPON CONSTANTS
# ============================================================

PROJECTILE_SPEED = 45.0
PROJECTILE_LIFETIME = 3.0
PROJECTILE_RADIUS = 0.12
PROJECTILE_LENGTH = 0.9
PROJECTILE_COLOUR = "#ffff55"

PLAYER_FIRE_COOLDOWN = 0.35
PLAYER_MUZZLE_HEIGHT = 1.15
PLAYER_MUZZLE_DISTANCE = 1.8

MUZZLE_FLASH_DURATION = 0.08
MUZZLE_FLASH_COLOUR = "#ffffff"


# ============================================================
# STAGE 6 ENEMY CONSTANTS
# ============================================================

ENEMY_COLOUR = "#ff4444"
ENEMY_DIM_COLOUR = "#992222"

ENEMY_MOVE_SPEED = 2.0   # here
ENEMY_TURN_SPEED = 45.0   # here
ENEMY_FIRE_COOLDOWN = 3 # here
ENEMY_PROJECTILE_SPEED = 16.0 # here




ENEMY_WAYPOINT_TOLERANCE = 0.75
ENEMY_MINIMUM_PLAYER_DISTANCE = 8.0

ENEMY_TANK_WIDTH = 2.8
ENEMY_TANK_HEIGHT = 1.8
ENEMY_TANK_LENGTH = 4.2

ENEMY_TURRET_WIDTH = 1.8
ENEMY_TURRET_HEIGHT = 0.8
ENEMY_TURRET_LENGTH = 2.0

ENEMY_GUN_LENGTH = 2.8

# ============================================================
# STAGE 7 ENEMY AI CONSTANTS
# ============================================================

ENEMY_STATE_PATROL = "PATROL"
ENEMY_STATE_CHASE = "CHASE"
ENEMY_STATE_AIM = "AIM"
ENEMY_STATE_SEARCH = "SEARCH"

ENEMY_PATROL_COLOUR = "#ff4444"
ENEMY_CHASE_COLOUR = "#ff8800"
ENEMY_AIM_COLOUR = "#ffff00"
ENEMY_SEARCH_COLOUR = "#ff44ff"

# Detect the player from farther away.
ENEMY_DETECTION_RANGE = 65.0

# Continue pursuing the player over a greater distance.
ENEMY_DISENGAGE_RANGE = 100.0

# Give enemies wider peripheral vision.
ENEMY_FIELD_OF_VIEW = 120.0

# Start aiming from slightly farther away.
ENEMY_ATTACK_RANGE = 24.0




ENEMY_AIM_TOLERANCE = 6.0

ENEMY_SEARCH_DURATION = 4.0
ENEMY_SEARCH_POSITION_TOLERANCE = 1.5

ENEMY_CHASE_SPEED_MULTIPLIER = 1.25

# ============================================================
# STAGE 8 COMBAT CONSTANTS
# ============================================================

PROJECTILE_OWNER_PLAYER = "PLAYER"
PROJECTILE_OWNER_ENEMY = "ENEMY"

PLAYER_MAX_HEALTH = 3
PLAYER_INVULNERABILITY_DURATION = 1.25
PLAYER_HIT_FLASH_DURATION = 0.20
PLAYER_COLLISION_RADIUS = 1.25

ENEMY_MAX_HEALTH = 2
ENEMY_COLLISION_RADIUS = 2.25

ENEMY_PROJECTILE_LIFETIME = 4.0
ENEMY_PROJECTILE_COLOUR = "#ff3333"

ENEMY_RESPAWN_DELAY = 5.0
ENEMY_DESTROY_SCORE = 100
ENEMY_HIT_SCORE = 25

EXPLOSION_DURATION = 0.65
EXPLOSION_INITIAL_SIZE = 0.4
EXPLOSION_EXPANSION_SPEED = 7.0
EXPLOSION_COLOUR = "#ffff55"

# ============================================================
# PLAYER TARGETING CONSTANTS
# ============================================================

PLAYER_TARGETING_ANGLE = 2.5
PLAYER_TARGETING_MAX_DISTANCE = 140.0

TARGET_LOCK_COLOUR = "#ffffff"
TARGET_THREAT_COLOUR = "#ffff00"


# ============================================================
# STAGE 9 SCENERY COLLISION CONSTANTS
# ============================================================

PLAYER_TANK_COLLISION_RADIUS = 1.35
ENEMY_TANK_COLLISION_RADIUS = 1.45

SCENERY_COLLISION_PADDING = 0.10
ROCK_COLLISION_SCALE = 0.68

IMPACT_DURATION = 0.18
IMPACT_INITIAL_SIZE = 0.18
IMPACT_EXPANSION_SPEED = 2.5
IMPACT_COLOUR = "#ffffff"

LINE_OF_SIGHT_START_HEIGHT = PLAYER_EYE_HEIGHT
LINE_OF_SIGHT_TARGET_HEIGHT = ENEMY_TANK_HEIGHT * 0.75

# ============================================================
# STAGE 10 RADAR CONSTANTS
# ============================================================

RADAR_PANEL_SIZE = 190
RADAR_RADIUS = 78
RADAR_MARGIN = 18

RADAR_RANGES = [
    35.0,
    70.0,
    120.0,
]

RADAR_DEFAULT_RANGE_INDEX = 1

RADAR_BACKGROUND_COLOUR = "#001108"
RADAR_GRID_COLOUR = "#006622"
RADAR_PLAYER_COLOUR = "#00ff55"
RADAR_COVERED_COLOUR = "#666666"
RADAR_PROJECTILE_COLOUR = "#ff3333"
RADAR_THREAT_COLOUR = "#ffff00"

RADAR_BLIP_SIZE = 5
RADAR_PROJECTILE_SIZE = 3

RADAR_INCOMING_DISTANCE = 30.0
RADAR_INCOMING_CLOSEST_APPROACH = 2.0

RADAR_EDGE_PADDING = 4


# ============================================================
# STAGE 11 MOVEMENT AND AVOIDANCE CONSTANTS
# ============================================================

ENEMY_AVOIDANCE_LOOKAHEAD = 4.5
ENEMY_AVOIDANCE_ANGLE = 40.0
ENEMY_AVOIDANCE_TURN_MULTIPLIER = 1.6

ENEMY_BLOCKED_TURN_ANGLE = 75.0
ENEMY_BLOCKED_RECOVERY_TIME = 0.8

ENEMY_SEPARATION_PADDING = 0.15
PLAYER_ENEMY_COLLISION_PADDING = 0.20

ENEMY_STATE_AVOID = "AVOID"

ENEMY_AVOID_COLOUR = "#00ffff"
ENEMY_ESCAPE_REVERSE_DISTANCE = 0.35

# ============================================================
# STAGE 12 GAME AND PROCEDURAL-WORLD CONSTANTS
# ============================================================

GAME_STATE_PLAYING = "PLAYING"
GAME_STATE_PLAYER_DESTROYED = "PLAYER_DESTROYED"
GAME_STATE_WAVE_COMPLETE = "WAVE_COMPLETE"
GAME_STATE_GAME_OVER = "GAME_OVER"
GAME_STATE_PAUSED = "PAUSED"

PLAYER_STARTING_LIVES = 3
PLAYER_RESPAWN_DELAY = 2.5
PLAYER_RESPAWN_INVULNERABILITY = 2.0

WAVE_COMPLETE_DELAY = 3.0
WAVE_COMPLETE_BONUS = 500
WAVE_BONUS_PER_WAVE = 100

ENEMIES_BASE_COUNT = 3
ENEMIES_PER_WAVE = 1
ENEMIES_MAXIMUM_COUNT = 7

WORLD_MIN_X = -52.0
WORLD_MAX_X = 52.0
WORLD_MIN_Z = 12.0
WORLD_MAX_Z = 125.0

SCENERY_COUNT_BASE = 14
SCENERY_COUNT_PER_WAVE = 2
SCENERY_COUNT_MAXIMUM = 30

SCENERY_EDGE_SEPARATION = 3.0
SCENERY_PLAYER_CLEAR_RADIUS = 14.0

ENEMY_SPAWN_MINIMUM_DISTANCE = 32.0
ENEMY_SPAWN_MAXIMUM_DISTANCE = 95.0
ENEMY_SPAWN_SEPARATION = 5.0

ENEMY_PATROL_POINT_COUNT = 4
ENEMY_PATROL_RADIUS_MINIMUM = 10.0
ENEMY_PATROL_RADIUS_MAXIMUM = 22.0

PLACEMENT_MAXIMUM_ATTEMPTS = 250

STAGE12_BASE_SEED = 12000

WAVE_SPEED_INCREASE = 0.05
WAVE_TURN_INCREASE = 0.03
WAVE_FIRE_COOLDOWN_REDUCTION = 0.04

WAVE_MAXIMUM_SPEED_MULTIPLIER = 1.35
WAVE_MAXIMUM_TURN_MULTIPLIER = 1.25
WAVE_MINIMUM_FIRE_MULTIPLIER = 0.65

ROCK_WIDTH_MINIMUM = 2.5
ROCK_WIDTH_MAXIMUM = 6.0
ROCK_HEIGHT_MINIMUM = 1.5
ROCK_HEIGHT_MAXIMUM = 3.8
ROCK_DEPTH_MINIMUM = 2.0
ROCK_DEPTH_MAXIMUM = 5.0

CUBE_SIZE_MINIMUM = 2.0
CUBE_SIZE_MAXIMUM = 5.0

PYRAMID_WIDTH_MINIMUM = 3.0
PYRAMID_WIDTH_MAXIMUM = 6.0
PYRAMID_HEIGHT_MINIMUM = 2.5
PYRAMID_HEIGHT_MAXIMUM = 5.5

# ============================================================
# VECTOR3
# ============================================================

@dataclass
class Vector3:
    """A three-dimensional vector."""

    x: float = 0.0
    y: float = 0.0
    z: float = 0.0

    def __add__(self, other):

        if not isinstance(other, Vector3):
            return NotImplemented

        return Vector3(
            self.x + other.x,
            self.y + other.y,
            self.z + other.z
        )

    def __sub__(self, other):

        if not isinstance(other, Vector3):
            return NotImplemented

        return Vector3(
            self.x - other.x,
            self.y - other.y,
            self.z - other.z
        )

    def __mul__(self, scalar):

        if not isinstance(scalar, (int, float)):
            return NotImplemented

        return Vector3(
            self.x * scalar,
            self.y * scalar,
            self.z * scalar
        )

    def __rmul__(self, scalar):

        return self.__mul__(scalar)

    def __truediv__(self, scalar):

        if not isinstance(scalar, (int, float)):
            return NotImplemented

        if abs(scalar) < EPSILON:
            raise ZeroDivisionError(
                "Cannot divide Vector3 by zero"
            )

        return Vector3(
            self.x / scalar,
            self.y / scalar,
            self.z / scalar
        )

    def magnitude_squared(self):

        return (
            self.x * self.x +
            self.y * self.y +
            self.z * self.z
        )

    def magnitude(self):

        return math.sqrt(
            self.magnitude_squared()
        )

    def normalized(self):

        length = self.magnitude()

        if length < EPSILON:
            return Vector3()

        return self / length

    def dot(self, other):

        return (
            self.x * other.x +
            self.y * other.y +
            self.z * other.z
        )

    def copy(self):

        return Vector3(
            self.x,
            self.y,
            self.z
        )


# ============================================================
# GENERAL HELPERS
# ============================================================






def generate_wave_enemies(
        generator,
        wave_number,
        player_position,
        solid_models
):
    enemies = []

    requested_count = (
        enemy_count_for_wave(
            wave_number
        )
    )

    speed_multiplier = (
        wave_speed_multiplier(
            wave_number
        )
    )

    turn_multiplier = (
        wave_turn_multiplier(
            wave_number
        )
    )

    fire_multiplier = (
        wave_fire_cooldown_multiplier(
            wave_number
        )
    )

    for _ in range(requested_count):
        spawn = generate_enemy_spawn_position(
            generator,
            player_position,
            enemies,
            solid_models
        )

        if spawn is None:
            break

        patrol_points = generate_patrol_points(
            generator,
            spawn,
            solid_models
        )

        if len(patrol_points) > 1:
            heading = heading_to_position(
                spawn,
                patrol_points[1]
            )
        else:
            heading = generator.uniform(
                0.0,
                360.0
            )

        enemy = EnemyTank(
            position=spawn,
            heading=heading,
            move_speed=(
                ENEMY_MOVE_SPEED *
                speed_multiplier
            ),
            turn_speed=(
                ENEMY_TURN_SPEED *
                turn_multiplier
            ),
            patrol_points=patrol_points
        )
        # Wave enemies remain destroyed until the next wave.
        enemy.automatic_respawn = False

        # These fields were added when enemy speeds became
        # individually configurable.
        if hasattr(
                enemy,
                "fire_cooldown"
        ):
            enemy.fire_cooldown = (
                ENEMY_FIRE_COOLDOWN *
                fire_multiplier
            )

        enemies.append(
            enemy
        )

    return enemies

def generate_patrol_points(
        generator,
        spawn_position,
        solid_models
):
    patrol_points = [
        spawn_position.copy()
    ]

    attempts = 0

    while (
        len(patrol_points) <
        ENEMY_PATROL_POINT_COUNT
        and
        attempts <
        PLACEMENT_MAXIMUM_ATTEMPTS
    ):
        attempts += 1

        angle = generator.uniform(
            0.0,
            math.tau
        )

        radius = generator.uniform(
            ENEMY_PATROL_RADIUS_MINIMUM,
            ENEMY_PATROL_RADIUS_MAXIMUM
        )

        candidate = Vector3(
            spawn_position.x +
            math.sin(angle) *
            radius,
            GROUND_Y,
            spawn_position.z +
            math.cos(angle) *
            radius
        )

        candidate = clamp_position_to_world(
            candidate
        )

        if tank_blocked_by_models(
                candidate,
                ENEMY_TANK_COLLISION_RADIUS,
                solid_models
        ):
            continue

        if any(
            horizontal_distance(
                candidate,
                existing_point
            ) < 4.0
            for existing_point
            in patrol_points
        ):
            continue

        patrol_points.append(
            candidate
        )

    return patrol_points

def generate_enemy_spawn_position(
        generator,
        player_position,
        existing_enemies,
        solid_models
):
    for _ in range(
            PLACEMENT_MAXIMUM_ATTEMPTS
    ):
        candidate = Vector3(
            generator.uniform(
                WORLD_MIN_X,
                WORLD_MAX_X
            ),
            GROUND_Y,
            generator.uniform(
                WORLD_MIN_Z,
                WORLD_MAX_Z
            )
        )

        if enemy_spawn_candidate_is_clear(
                candidate,
                player_position,
                existing_enemies,
                solid_models
        ):
            return candidate

    return None

def enemy_spawn_candidate_is_clear(
        candidate_position,
        player_position,
        existing_enemies,
        solid_models
):
    player_distance = horizontal_distance(
        candidate_position,
        player_position
    )

    if (
        player_distance <
        ENEMY_SPAWN_MINIMUM_DISTANCE
        or
        player_distance >
        ENEMY_SPAWN_MAXIMUM_DISTANCE
    ):
        return False

    if tank_blocked_by_models(
            candidate_position,
            ENEMY_TANK_COLLISION_RADIUS,
            solid_models
    ):
        return False

    for enemy in existing_enemies:
        required_distance = (
            ENEMY_TANK_COLLISION_RADIUS *
            2.0 +
            ENEMY_SPAWN_SEPARATION
        )

        if (
            horizontal_distance(
                candidate_position,
                enemy.position
            ) <
            required_distance
        ):
            return False

    return True



def generate_procedural_scenery(
        generator,
        wave_number,
        player_position
):
    """
    Generate safely separated solid scenery.
    """
    requested_count = (
        scenery_count_for_wave(
            wave_number
        )
    )

    models = []
    attempts = 0

    while (
        len(models) < requested_count
        and
        attempts <
        PLACEMENT_MAXIMUM_ATTEMPTS
    ):
        attempts += 1

        position = Vector3(
            generator.uniform(
                WORLD_MIN_X,
                WORLD_MAX_X
            ),
            GROUND_Y,
            generator.uniform(
                WORLD_MIN_Z,
                WORLD_MAX_Z
            )
        )

        candidate = (
            create_random_scenery_model(
                generator,
                position
            )
        )

        if not scenery_position_is_clear(
                candidate,
                models,
                player_position
        ):
            continue

        models.append(
            candidate
        )

    return models


def create_random_scenery_model(
        generator,
        position
):
    """
    Create one randomly selected solid scenery object.

    Selection probabilities:
    - Rock:    50%
    - Cube:    30%
    - Pyramid: 20%

    Rock collision cylinders are reduced slightly because the default
    enclosing circle is noticeably wider than the visible rock along
    its sides.
    """
    selection = generator.random()

    if selection < 0.50:
        model = create_rock_model(
            position=position,
            width=generator.uniform(
                ROCK_WIDTH_MINIMUM,
                ROCK_WIDTH_MAXIMUM
            ),
            height=generator.uniform(
                ROCK_HEIGHT_MINIMUM,
                ROCK_HEIGHT_MAXIMUM
            ),
            depth=generator.uniform(
                ROCK_DEPTH_MINIMUM,
                ROCK_DEPTH_MAXIMUM
            )
        )

    elif selection < 0.80:
        size = generator.uniform(
            CUBE_SIZE_MINIMUM,
            CUBE_SIZE_MAXIMUM
        )

        model = create_cube_model(
            position=Vector3(
                position.x,
                size / 2.0,
                position.z
            ),
            size=size
        )

    else:
        width = generator.uniform(
            PYRAMID_WIDTH_MINIMUM,
            PYRAMID_WIDTH_MAXIMUM
        )

        height = generator.uniform(
            PYRAMID_HEIGHT_MINIMUM,
            PYRAMID_HEIGHT_MAXIMUM
        )

        model = create_pyramid_model(
            position=Vector3(
                position.x,
                0.0,
                position.z
            ),
            width=width,
            height=height,
            depth=width
        )

    # Calculate the ordinary enclosing collision cylinder.
    model.configure_collision_from_vertices()

    # The irregular rock is substantially narrower along its sides
    # than its enclosing diagonal circle. Reduce only the horizontal
    # radius while keeping the full vertical collision range.
    if model.name == "Rock":
        model.collision_radius *= (
            ROCK_COLLISION_SCALE
        )

    return model


def scenery_position_is_clear(
        candidate_model,
        existing_models,
        player_position
):
    """
    Return True when a scenery candidate is safely separated from
    the player and existing solid scenery.
    """
    if not position_inside_world_bounds(
            candidate_model.position
    ):
        return False

    player_clear_distance = (
        candidate_model.collision_radius +
        SCENERY_PLAYER_CLEAR_RADIUS
    )

    if (
        horizontal_distance(
            candidate_model.position,
            player_position
        ) <
        player_clear_distance
    ):
        return False

    for existing_model in existing_models:
        if not existing_model.is_solid:
            continue

        minimum_distance = (
            candidate_model.collision_radius +
            existing_model.collision_radius +
            SCENERY_EDGE_SEPARATION
        )

        if (
            horizontal_distance(
                candidate_model.position,
                existing_model.position
            ) <
            minimum_distance
        ):
            return False

    return True


def position_inside_world_bounds(position):
    return (
        WORLD_MIN_X <=
        position.x <=
        WORLD_MAX_X
        and
        WORLD_MIN_Z <=
        position.z <=
        WORLD_MAX_Z
    )


def clamp_position_to_world(position):
    return Vector3(
        clamp(
            position.x,
            WORLD_MIN_X,
            WORLD_MAX_X
        ),
        GROUND_Y,
        clamp(
            position.z,
            WORLD_MIN_Z,
            WORLD_MAX_Z
        )
    )


def enemy_count_for_wave(wave_number):
    """
    Return the number of enemies for a wave.
    """
    wave_number = max(
        1,
        int(wave_number)
    )

    return min(
        ENEMIES_MAXIMUM_COUNT,
        ENEMIES_BASE_COUNT +
        (
            wave_number - 1
        ) * ENEMIES_PER_WAVE
    )


def scenery_count_for_wave(wave_number):
    """
    Return the number of solid scenery objects for a wave.
    """
    wave_number = max(
        1,
        int(wave_number)
    )

    return min(
        SCENERY_COUNT_MAXIMUM,
        SCENERY_COUNT_BASE +
        (
            wave_number - 1
        ) * SCENERY_COUNT_PER_WAVE
    )


def wave_speed_multiplier(wave_number):
    wave_number = max(
        1,
        int(wave_number)
    )

    return min(
        WAVE_MAXIMUM_SPEED_MULTIPLIER,
        1.0 +
        (
            wave_number - 1
        ) * WAVE_SPEED_INCREASE
    )


def wave_turn_multiplier(wave_number):
    wave_number = max(
        1,
        int(wave_number)
    )

    return min(
        WAVE_MAXIMUM_TURN_MULTIPLIER,
        1.0 +
        (
            wave_number - 1
        ) * WAVE_TURN_INCREASE
    )


def wave_fire_cooldown_multiplier(
        wave_number
):
    wave_number = max(
        1,
        int(wave_number)
    )

    return max(
        WAVE_MINIMUM_FIRE_MULTIPLIER,
        1.0 -
        (
            wave_number - 1
        ) * WAVE_FIRE_COOLDOWN_REDUCTION
    )


def wave_completion_bonus(wave_number):
    wave_number = max(
        1,
        int(wave_number)
    )

    return (
        WAVE_COMPLETE_BONUS +
        (
            wave_number - 1
        ) * WAVE_BONUS_PER_WAVE
    )

def positions_collide(
        position_a,
        radius_a,
        position_b,
        radius_b
):
    """
    Perform a spherical collision test between two world positions.
    """
    combined_radius = (
        radius_a +
        radius_b
    )

    return (
        distance_3d(
            position_a,
            position_b
        ) <= combined_radius
    )

def horizontal_distance(
        position_a,
        position_b
):
    """
    Return the distance between two positions on the X/Z plane.
    """
    difference_x = (
        position_b.x -
        position_a.x
    )

    difference_z = (
        position_b.z -
        position_a.z
    )

    return math.sqrt(
        difference_x * difference_x +
        difference_z * difference_z
    )


def absolute_heading_difference(
        heading_a,
        heading_b
):
    """
    Return the unsigned smallest difference between two headings.
    """
    return abs(
        shortest_angle_difference(
            heading_a,
            heading_b
        )
    )


def position_within_field_of_view(
        observer_position,
        observer_heading,
        target_position,
        field_of_view
):
    """
    Return True when a target lies within the observer's horizontal
    field of view.

    A field of view of 110 degrees means 55 degrees to either side
    of the observer's current heading.
    """
    target_heading = heading_to_position(
        observer_position,
        target_position
    )

    heading_difference = (
        absolute_heading_difference(
            observer_heading,
            target_heading
        )
    )

    return (
        heading_difference <=
        field_of_view / 2.0
    )

def heading_to_position(
        start_position,
        target_position
):
    """
    Return the heading from start_position to target_position.

    Heading zero points along positive Z.
    """
    difference = (
        target_position -
        start_position
    )

    return normalize_angle(
        math.degrees(
            math.atan2(
                difference.x,
                difference.z
            )
        )
    )

def position_from_heading(
        position,
        heading,
        distance
):
    """
    Return a new ground-plane position a given distance ahead.

    Heading zero points along positive Z.
    Heading 90 points along positive X.
    """
    angle = math.radians(
        heading
    )

    return Vector3(
        position.x +
        math.sin(angle) *
        distance,

        position.y,

        position.z +
        math.cos(angle) *
        distance
    )

def circles_overlap(
        position_a,
        radius_a,
        position_b,
        radius_b,
        padding=0.0
):
    """
    Return True when two horizontal collision circles overlap.
    """
    required_distance = (
        radius_a +
        radius_b +
        padding
    )

    return (
        horizontal_distance(
            position_a,
            position_b
        ) <
        required_distance
    )

def tank_blocked_by_models(
        position,
        tank_radius,
        models
):
    """
    Return True when a tank overlaps any active solid model.
    """
    for model in models:
        if not model.is_solid:
            continue

        if circles_overlap(
                position,
                tank_radius,
                model.position,
                model.collision_radius
        ):
            return True

    return False

def tank_blocked_by_enemies(
        position,
        tank_radius,
        enemies,
        ignored_enemy=None
):
    """
    Return True when a position overlaps an active enemy tank.
    """
    for enemy in enemies:
        if enemy is ignored_enemy:
            continue

        if not enemy.active:
            continue

        if circles_overlap(
                position,
                tank_radius,
                enemy.position,
                ENEMY_TANK_COLLISION_RADIUS,
                ENEMY_SEPARATION_PADDING
        ):
            return True

    return False

def tank_blocked_by_player(
        position,
        tank_radius,
        player_position
):
    """
    Return True when an enemy would overlap the player tank.
    """
    return circles_overlap(
        position,
        tank_radius,
        player_position,
        PLAYER_TANK_COLLISION_RADIUS,
        PLAYER_ENEMY_COLLISION_PADDING
    )

def candidate_position_is_clear(
        position,
        tank_radius,
        solid_models,
        enemies=None,
        ignored_enemy=None,
        player_position=None
):
    """
    Test a proposed tank position against scenery, enemies, and
    optionally the player.
    """
    if tank_blocked_by_models(
            position,
            tank_radius,
            solid_models
    ):
        return False

    if (
        enemies is not None
        and
        tank_blocked_by_enemies(
            position,
            tank_radius,
            enemies,
            ignored_enemy
        )
    ):
        return False

    if (
        player_position is not None
        and
        tank_blocked_by_player(
            position,
            tank_radius,
            player_position
        )
    ):
        return False

    return True






def shortest_angle_difference(
        current_angle,
        target_angle
):
    """
    Return the shortest signed rotation from current to target.

    Positive means turn right.
    Negative means turn left.
    """
    difference = (
        target_angle -
        current_angle +
        180.0
    ) % 360.0 - 180.0

    return difference


def move_angle_towards(
        current_angle,
        target_angle,
        maximum_change
):
    """
    Rotate current_angle towards target_angle without overshooting.
    """
    difference = shortest_angle_difference(
        current_angle,
        target_angle
    )

    if abs(difference) <= maximum_change:
        return normalize_angle(
            target_angle
        )

    if difference > 0.0:
        return normalize_angle(
            current_angle +
            maximum_change
        )

    return normalize_angle(
        current_angle -
        maximum_change
    )




def normalize_angle(angle):
    """Return an angle in the range 0 to less than 360."""

    return angle % 360.0


def distance_3d(a, b):

    return (b - a).magnitude()


def lerp(a, b, amount):

    return a + (b - a) * amount


def lerp_vector(a, b, amount):

    return Vector3(
        lerp(a.x, b.x, amount),
        lerp(a.y, b.y, amount),
        lerp(a.z, b.z, amount)
    )

def clamp(value, minimum, maximum):
    """Limit value to the inclusive minimum and maximum."""
    return max(
        minimum,
        min(maximum, value)
    )


def hex_colour_to_rgb(colour):
    """
    Convert a colour such as '#00ff55' into an RGB tuple.
    """
    clean_colour = colour.lstrip("#")

    if len(clean_colour) != 6:
        raise ValueError(
            "Colour must use six hexadecimal digits"
        )

    return (
        int(clean_colour[0:2], 16),
        int(clean_colour[2:4], 16),
        int(clean_colour[4:6], 16)
    )


def rgb_to_hex(red, green, blue):
    """Convert RGB components into a Tkinter colour string."""
    red = int(clamp(red, 0, 255))
    green = int(clamp(green, 0, 255))
    blue = int(clamp(blue, 0, 255))

    return f"#{red:02x}{green:02x}{blue:02x}"


def scale_colour(colour, brightness):
    """
    Scale the brightness of a hexadecimal colour.

    brightness 1.0 returns the original colour.
    brightness 0.0 returns black.
    """
    brightness = clamp(
        brightness,
        0.0,
        1.0
    )

    red, green, blue = hex_colour_to_rgb(
        colour
    )

    return rgb_to_hex(
        red * brightness,
        green * brightness,
        blue * brightness
    )


def distance_brightness(
        distance,
        full_bright_distance=FULL_BRIGHT_DISTANCE,
        dim_distance=DIM_DISTANCE
):
    """
    Return a brightness value based on distance.

    Objects nearer than full_bright_distance remain fully bright.
    Objects fade towards a minimum brightness as they approach
    dim_distance.
    """
    if distance <= full_bright_distance:
        return 1.0

    if distance >= dim_distance:
        return 0.22

    fade_range = (
        dim_distance -
        full_bright_distance
    )

    fade_amount = (
        distance -
        full_bright_distance
    ) / fade_range

    return lerp(
        1.0,
        0.22,
        fade_amount
    )





# ============================================================
# ROTATION
# ============================================================

def rotate_x(point, angle_degrees):

    angle = math.radians(angle_degrees)

    cos_a = math.cos(angle)
    sin_a = math.sin(angle)

    return Vector3(
        point.x,
        point.y * cos_a - point.z * sin_a,
        point.y * sin_a + point.z * cos_a
    )


def rotate_y(point, angle_degrees):

    angle = math.radians(angle_degrees)

    cos_a = math.cos(angle)
    sin_a = math.sin(angle)

    return Vector3(
        point.x * cos_a + point.z * sin_a,
        point.y,
        -point.x * sin_a + point.z * cos_a
    )


def rotate_z(point, angle_degrees):

    angle = math.radians(angle_degrees)

    cos_a = math.cos(angle)
    sin_a = math.sin(angle)

    return Vector3(
        point.x * cos_a - point.y * sin_a,
        point.x * sin_a + point.y * cos_a,
        point.z
    )


def rotate_point(
        point,
        pitch=0.0,
        yaw=0.0,
        roll=0.0
):

    result = point

    if abs(pitch) > EPSILON:
        result = rotate_x(
            result,
            pitch
        )

    if abs(yaw) > EPSILON:
        result = rotate_y(
            result,
            yaw
        )

    if abs(roll) > EPSILON:
        result = rotate_z(
            result,
            roll
        )

    return result


# ============================================================
# STAGE 10 RADAR HELPERS
# ============================================================

def rotate_horizontal_vector(
        x,
        z,
        angle_degrees
):
    """
    Rotate a horizontal X/Z vector.

    Positive angles rotate clockwise in the game's heading system.
    """
    angle_radians = math.radians(
        angle_degrees
    )

    cosine = math.cos(
        angle_radians
    )

    sine = math.sin(
        angle_radians
    )

    rotated_x = (
        x * cosine -
        z * sine
    )

    rotated_z = (
        x * sine +
        z * cosine
    )

    return (
        rotated_x,
        rotated_z
    )


def world_to_radar_coordinates(
        player_position,
        player_heading,
        object_position,
        radar_range,
        radar_radius
):
    """
    Convert a world position to player-relative radar coordinates.

    The player is at (0, 0) and always faces towards negative radar Y.
    The result is:

        radar_x,
        radar_y,
        distance,
        inside_range
    """
    if radar_range <= 0.0:
        raise ValueError(
            "Radar range must be positive"
        )

    if radar_radius <= 0.0:
        raise ValueError(
            "Radar radius must be positive"
        )

    relative_x = (
        object_position.x -
        player_position.x
    )

    relative_z = (
        object_position.z -
        player_position.z
    )

    distance = math.sqrt(
        relative_x * relative_x +
        relative_z * relative_z
    )

    # Rotate the world around the player so that the player's
    # current heading always appears at the top of the radar.
    rotated_x, rotated_z = (
        rotate_horizontal_vector(
            relative_x,
            relative_z,
            player_heading
        )
    )

    scale = (
        radar_radius /
        radar_range
    )

    radar_x = (
        rotated_x *
        scale
    )

    # Positive world-forward becomes upward on the Tkinter canvas.
    radar_y = (
        -rotated_z *
        scale
    )

    inside_range = (
        distance <= radar_range
    )

    return (
        radar_x,
        radar_y,
        distance,
        inside_range
    )


def clamp_radar_coordinates(
        radar_x,
        radar_y,
        maximum_radius
):
    """
    Clamp radar coordinates to a circular radar edge.
    """
    distance = math.sqrt(
        radar_x * radar_x +
        radar_y * radar_y
    )

    if (
        distance <= maximum_radius
        or
        distance <= EPSILON
    ):
        return (
            radar_x,
            radar_y
        )

    scale = (
        maximum_radius /
        distance
    )

    return (
        radar_x * scale,
        radar_y * scale
    )


def enemy_radar_colour(
        enemy,
        covered=False
):
    """
    Return a radar colour for an enemy contact.
    """
    if covered:
        return RADAR_COVERED_COLOUR

    colours = {
        ENEMY_STATE_PATROL:
            ENEMY_PATROL_COLOUR,

        ENEMY_STATE_CHASE:
            ENEMY_CHASE_COLOUR,

        ENEMY_STATE_AIM:
            ENEMY_AIM_COLOUR,

        ENEMY_STATE_SEARCH:
            ENEMY_SEARCH_COLOUR,
            
            ENEMY_STATE_AVOID:
                ENEMY_AVOID_COLOUR,
                
        ENEMY_STATE_AVOID:
            ENEMY_AVOID_COLOUR,
    }

    return colours.get(
        enemy.state,
        ENEMY_PATROL_COLOUR
    )


def projectile_closest_approach(
        projectile_position,
        projectile_direction,
        target_position
):
    """
    Return the forward distance to closest approach and the closest
    horizontal separation from a projectile ray to a target.

    A negative forward distance means the projectile is moving away.
    """
    direction = Vector3(
        projectile_direction.x,
        0.0,
        projectile_direction.z
    ).normalized()

    to_target = Vector3(
        target_position.x -
        projectile_position.x,
        0.0,
        target_position.z -
        projectile_position.z
    )

    forward_distance = (
        to_target.dot(
            direction
        )
    )

    if forward_distance < 0.0:
        return (
            forward_distance,
            to_target.magnitude()
        )

    closest_point = (
        projectile_position +
        direction *
        forward_distance
    )

    closest_separation = horizontal_distance(
        closest_point,
        target_position
    )

    return (
        forward_distance,
        closest_separation
    )


def projectile_threatens_player(
        projectile,
        player_position,
        maximum_distance=RADAR_INCOMING_DISTANCE,
        maximum_separation=RADAR_INCOMING_CLOSEST_APPROACH
):
    """
    Return True when an active enemy projectile is approaching the
    player closely enough to be considered an incoming threat.
    """
    if not projectile.active:
        return False

    if not projectile.belongs_to_enemy():
        return False

    current_distance = horizontal_distance(
        projectile.position,
        player_position
    )

    if current_distance > maximum_distance:
        return False

    forward_distance, closest_separation = (
        projectile_closest_approach(
            projectile.position,
            projectile.direction,
            player_position
        )
    )

    return (
        forward_distance >= 0.0
        and
        closest_separation <=
        maximum_separation
    )


# ============================================================
# CAMERA
# ============================================================

@dataclass
class Camera:

    position: Vector3 = field(
        default_factory=Vector3
    )

    yaw: float = 0.0
    pitch: float = 0.0
    roll: float = 0.0

    focal_length: float = DEFAULT_FOCAL_LENGTH
    near_plane: float = DEFAULT_NEAR_PLANE


def world_to_camera(point, camera):
    """Transform a world-space point into camera space."""

    result = point - camera.position

    if abs(camera.roll) > EPSILON:
        result = rotate_z(
            result,
            -camera.roll
        )

    if abs(camera.pitch) > EPSILON:
        result = rotate_x(
            result,
            -camera.pitch
        )

    if abs(camera.yaw) > EPSILON:
        result = rotate_y(
            result,
            -camera.yaw
        )

    return result


# ============================================================
# PROJECTION
# ============================================================

def project_camera_point(
        point,
        screen_width=SCREEN_WIDTH,
        screen_height=SCREEN_HEIGHT,
        focal_length=DEFAULT_FOCAL_LENGTH,
        near_plane=DEFAULT_NEAR_PLANE
):

    if point.z <= near_plane:
        return None

    centre_x = screen_width / 2.0
    centre_y = screen_height / 2.0

    screen_x = (
        centre_x +
        focal_length * point.x / point.z
    )

    screen_y = (
        centre_y -
        focal_length * point.y / point.z
    )

    return screen_x, screen_y


def project_point(
        point,
        camera,
        screen_width=SCREEN_WIDTH,
        screen_height=SCREEN_HEIGHT
):

    camera_point = world_to_camera(
        point,
        camera
    )

    return project_camera_point(
        camera_point,
        screen_width,
        screen_height,
        camera.focal_length,
        camera.near_plane
    )


# ============================================================
# NEAR-PLANE CLIPPING
# ============================================================

def clip_line_to_near_plane(
        point_a,
        point_b,
        near_plane
):

    clipping_z = near_plane + 0.000001

    a_visible = point_a.z > near_plane
    b_visible = point_b.z > near_plane

    if a_visible and b_visible:

        return point_a, point_b

    if not a_visible and not b_visible:

        return None

    z_difference = point_b.z - point_a.z

    if abs(z_difference) < EPSILON:
        return None

    amount = (
        clipping_z - point_a.z
    ) / z_difference

    amount = max(
        0.0,
        min(1.0, amount)
    )

    intersection = lerp_vector(
        point_a,
        point_b,
        amount
    )

    if a_visible:
        return point_a, intersection

    return intersection, point_b


# ============================================================
# STAGE 9 SWEPT COLLISION HELPERS
# ============================================================


def enemy_spawn_is_clear(
        spawn_position,
        solid_models
):
    """
    Return True when an enemy spawn does not overlap scenery.
    """
    return not tank_blocked_by_models(
        spawn_position,
        ENEMY_TANK_COLLISION_RADIUS,
        solid_models
    )



def point_on_segment(
        start,
        end,
        amount
):
    """
    Return a point between start and end.

    amount 0.0 returns start.
    amount 1.0 returns end.
    """
    return start + (
        end - start
    ) * amount


def segment_circle_intersection_parameter(
        start,
        end,
        circle_centre,
        circle_radius
):
    """
    Return the earliest intersection parameter between a horizontal
    X/Z line segment and a circle.

    Return None when there is no intersection.
    """
    start_x = (
        start.x -
        circle_centre.x
    )

    start_z = (
        start.z -
        circle_centre.z
    )

    movement_x = (
        end.x -
        start.x
    )

    movement_z = (
        end.z -
        start.z
    )

    a = (
        movement_x * movement_x +
        movement_z * movement_z
    )

    c = (
        start_x * start_x +
        start_z * start_z -
        circle_radius * circle_radius
    )

    # The segment begins inside the circle.
    if c <= 0.0:
        return 0.0

    if a <= EPSILON:
        return None

    b = 2.0 * (
        start_x * movement_x +
        start_z * movement_z
    )

    discriminant = (
        b * b -
        4.0 * a * c
    )

    if discriminant < 0.0:
        return None

    square_root = math.sqrt(
        discriminant
    )

    first = (
        -b -
        square_root
    ) / (
        2.0 * a
    )

    second = (
        -b +
        square_root
    ) / (
        2.0 * a
    )

    valid_parameters = [
        parameter
        for parameter in (
            first,
            second
        )
        if (
            -EPSILON <= parameter <=
            1.0 + EPSILON
        )
    ]

    if not valid_parameters:
        return None

    return clamp(
        min(valid_parameters),
        0.0,
        1.0
    )


def segment_vertical_cylinder_intersection(
        start,
        end,
        centre,
        radius,
        minimum_y,
        maximum_y
):
    """
    Return the earliest collision with a vertical cylinder.

    The cylinder uses a horizontal circular footprint and explicit
    lower and upper Y limits.
    """
    parameter = (
        segment_circle_intersection_parameter(
            start,
            end,
            centre,
            radius
        )
    )

    if parameter is None:
        return None

    collision_point = point_on_segment(
        start,
        end,
        parameter
    )

    if (
        collision_point.y <
        minimum_y - EPSILON
        or
        collision_point.y >
        maximum_y + EPSILON
    ):
        return None

    return (
        parameter,
        collision_point
    )


def segment_sphere_intersection(
        start,
        end,
        centre,
        radius
):
    """
    Return the earliest 3D line-segment intersection with a sphere.
    """
    movement = (
        end -
        start
    )

    offset = (
        start -
        centre
    )

    a = movement.dot(
        movement
    )

    c = (
        offset.dot(
            offset
        ) -
        radius * radius
    )

    if c <= 0.0:
        return (
            0.0,
            start.copy()
        )

    if a <= EPSILON:
        return None

    b = 2.0 * offset.dot(
        movement
    )

    discriminant = (
        b * b -
        4.0 * a * c
    )

    if discriminant < 0.0:
        return None

    square_root = math.sqrt(
        discriminant
    )

    first = (
        -b -
        square_root
    ) / (
        2.0 * a
    )

    second = (
        -b +
        square_root
    ) / (
        2.0 * a
    )

    valid_parameters = [
        parameter
        for parameter in (
            first,
            second
        )
        if (
            -EPSILON <= parameter <=
            1.0 + EPSILON
        )
    ]

    if not valid_parameters:
        return None

    parameter = clamp(
        min(valid_parameters),
        0.0,
        1.0
    )

    return (
        parameter,
        point_on_segment(
            start,
            end,
            parameter
        )
    )


def model_blocks_segment(
        start,
        end,
        model,
        extra_radius=0.0
):
    """
    Test a segment against a solid scenery model.
    """
    if not model.is_solid:
        return None

    return segment_vertical_cylinder_intersection(
        start=start,
        end=end,
        centre=model.position,
        radius=(
            model.collision_radius +
            extra_radius
        ),
        minimum_y=model.collision_min_y,
        maximum_y=model.collision_max_y
    )


def nearest_scenery_collision(
        start,
        end,
        solid_models,
        extra_radius=0.0
):
    """
    Return the nearest solid-scenery collision along a segment.

    The result is:
        (parameter, collision_point, model)

    Return None when nothing blocks the segment.
    """
    nearest = None

    for model in solid_models:
        collision = model_blocks_segment(
            start,
            end,
            model,
            extra_radius
        )

        if collision is None:
            continue

        parameter, collision_point = (
            collision
        )

        if (
            nearest is None
            or
            parameter < nearest[0]
        ):
            nearest = (
                parameter,
                collision_point,
                model
            )

    return nearest


def scenery_blocks_line_of_sight(
        start,
        end,
        solid_models
):
    """
    Return True when solid scenery blocks the segment.
    """
    return (
        nearest_scenery_collision(
            start,
            end,
            solid_models
        ) is not None
    )


# ============================================================
# WIREFRAME MODEL
# ============================================================

@dataclass
class WireframeModel:
    name: str
    vertices: list
    edges: list

    position: Vector3 = field(
        default_factory=Vector3
    )

    rotation: Vector3 = field(
        default_factory=Vector3
    )

    scale: Vector3 = field(
        default_factory=lambda: Vector3(
            1.0,
            1.0,
            1.0
        )
    )

    colour: str = VECTOR_COLOUR
    line_width: int = 2

    distance_fade: bool = True
    maximum_render_distance: float = MAX_RENDER_DISTANCE

    # Stage 9 collision metadata.
    is_solid: bool = False
    collision_radius: float = 0.0
    collision_min_y: float = 0.0
    collision_max_y: float = 0.0

    def validate(self):
        vertex_count = len(
            self.vertices
        )

        for edge in self.edges:
            if len(edge) != 2:
                return False

            start_index, end_index = edge

            if not 0 <= start_index < vertex_count:
                return False

            if not 0 <= end_index < vertex_count:
                return False

        return True

    def transform_vertex(self, vertex):
        scaled = Vector3(
            vertex.x * self.scale.x,
            vertex.y * self.scale.y,
            vertex.z * self.scale.z
        )

        rotated = rotate_point(
            scaled,
            pitch=self.rotation.x,
            yaw=self.rotation.y,
            roll=self.rotation.z
        )

        return rotated + self.position

    def transformed_vertices(self):
        return [
            self.transform_vertex(vertex)
            for vertex in self.vertices
        ]

    def distance_from(self, position):
        return distance_3d(
            self.position,
            position
        )

    def is_within_render_distance(self, position):
        return (
            self.distance_from(position) <=
            self.maximum_render_distance
        )

    def configure_collision_from_vertices(
            self,
            padding=SCENERY_COLLISION_PADDING
    ):
        """
        Create a vertical-cylinder collision bound from the model's
        transformed vertices.

        This is suitable for static battlefield scenery including
        cubes, pyramids, and rocks.
        """
        transformed = (
            self.transformed_vertices()
        )

        if not transformed:
            self.is_solid = False
            self.collision_radius = 0.0
            return

        maximum_horizontal_distance = 0.0

        for vertex in transformed:
            difference_x = (
                vertex.x -
                self.position.x
            )

            difference_z = (
                vertex.z -
                self.position.z
            )

            horizontal_radius = math.sqrt(
                difference_x * difference_x +
                difference_z * difference_z
            )

            maximum_horizontal_distance = max(
                maximum_horizontal_distance,
                horizontal_radius
            )

        self.collision_radius = (
            maximum_horizontal_distance +
            padding
        )

        self.collision_min_y = min(
            vertex.y
            for vertex in transformed
        )

        self.collision_max_y = max(
            vertex.y
            for vertex in transformed
        )

        self.is_solid = (
            self.collision_radius >
            EPSILON
            and
            self.collision_max_y >=
            self.collision_min_y
        )

    def disable_collision(self):
        self.is_solid = False
        self.collision_radius = 0.0
        self.collision_min_y = 0.0
        self.collision_max_y = 0.0


# ============================================================
# MODEL FACTORIES
# ============================================================

def tank_position_blocked(
        position,
        tank_radius,
        solid_models
):
    """
    Return True when a tank's horizontal collision circle overlaps
    solid scenery.
    """
    for model in solid_models:
        if not model.is_solid:
            continue

        if (
            horizontal_distance(
                position,
                model.position
            ) <=
            tank_radius +
            model.collision_radius
        ):
            return True

    return False

def create_explosion_model(
        position,
        size=EXPLOSION_INITIAL_SIZE,
        colour=EXPLOSION_COLOUR
):
    """
    Create a radiating wireframe explosion.
    """
    vertices = [
        Vector3(),
        Vector3(size, 0.0, 0.0),
        Vector3(-size, 0.0, 0.0),
        Vector3(0.0, size, 0.0),
        Vector3(0.0, -size, 0.0),
        Vector3(0.0, 0.0, size),
        Vector3(0.0, 0.0, -size),

        Vector3(size, size, size),
        Vector3(-size, size, size),
        Vector3(size, size, -size),
        Vector3(-size, size, -size),

        Vector3(size, -size, size),
        Vector3(-size, -size, size),
        Vector3(size, -size, -size),
        Vector3(-size, -size, -size),
    ]

    edges = [
        (0, 1),
        (0, 2),
        (0, 3),
        (0, 4),
        (0, 5),
        (0, 6),

        (0, 7),
        (0, 8),
        (0, 9),
        (0, 10),
        (0, 11),
        (0, 12),
        (0, 13),
        (0, 14),
    ]

    return WireframeModel(
        name="Explosion",
        vertices=vertices,
        edges=edges,
        position=position.copy(),
        colour=colour,
        line_width=2,
        distance_fade=False,
        maximum_render_distance=MAX_RENDER_DISTANCE
    )


def create_cube_model(
        position=None,
        size=2.0,
        colour=VECTOR_COLOUR
):

    if position is None:
        position = Vector3()

    half = size / 2.0

    vertices = [
        Vector3(-half, -half, -half),
        Vector3(half, -half, -half),
        Vector3(half, -half, half),
        Vector3(-half, -half, half),

        Vector3(-half, half, -half),
        Vector3(half, half, -half),
        Vector3(half, half, half),
        Vector3(-half, half, half),
    ]

    edges = [
        (0, 1), (1, 2), (2, 3), (3, 0),
        (4, 5), (5, 6), (6, 7), (7, 4),
        (0, 4), (1, 5), (2, 6), (3, 7),
    ]

    return WireframeModel(
        name="Cube",
        vertices=vertices,
        edges=edges,
        position=position,
        colour=colour
    )


def create_pyramid_model(
        position=None,
        width=3.0,
        height=3.0,
        depth=3.0,
        colour=VECTOR_COLOUR
):

    if position is None:
        position = Vector3()

    half_width = width / 2.0
    half_depth = depth / 2.0
    half_height = height / 2.0

    vertices = [
        Vector3(
            -half_width,
            -half_height,
            -half_depth
        ),
        Vector3(
            half_width,
            -half_height,
            -half_depth
        ),
        Vector3(
            half_width,
            -half_height,
            half_depth
        ),
        Vector3(
            -half_width,
            -half_height,
            half_depth
        ),
        Vector3(
            0,
            half_height,
            0
        ),
    ]

    edges = [
        (0, 1), (1, 2), (2, 3), (3, 0),
        (0, 4), (1, 4), (2, 4), (3, 4),
    ]

    return WireframeModel(
        name="Pyramid",
        vertices=vertices,
        edges=edges,
        position=position,
        colour=colour
    )


def create_marker_model(
        position=None,
        height=2.0,
        width=0.6,
        colour=DIM_VECTOR_COLOUR
):
    """
    Create a simple upright battlefield marker.
    """

    if position is None:
        position = Vector3()

    half_width = width / 2.0

    vertices = [
        Vector3(-half_width, 0.0, 0.0),
        Vector3(half_width, 0.0, 0.0),
        Vector3(0.0, height, 0.0),
    ]

    edges = [
        (0, 1),
        (0, 2),
        (1, 2),
    ]

    return WireframeModel(
        name="Marker",
        vertices=vertices,
        edges=edges,
        position=position,
        colour=colour,
        line_width=1
    )

def create_ground_grid_model(
        half_width=GRID_HALF_WIDTH,
        near_z=GRID_NEAR_Z,
        far_z=GRID_FAR_Z,
        spacing=GRID_SPACING
):
    """
    Create a fixed world-space ground grid.

    The grid is one wireframe model so that it can be rendered
    using the existing Stage 3 line renderer.
    """
    if half_width <= 0:
        raise ValueError(
            "Grid half-width must be positive"
        )

    if spacing <= 0:
        raise ValueError(
            "Grid spacing must be positive"
        )

    if far_z <= near_z:
        raise ValueError(
            "Grid far Z must be greater than near Z"
        )

    vertices = []
    edges = []

    def add_line(start, end):
        start_index = len(vertices)
        vertices.append(start)

        end_index = len(vertices)
        vertices.append(end)

        edges.append(
            (start_index, end_index)
        )

    x = -half_width
    while x <= half_width + EPSILON:
        add_line(
            Vector3(
                x,
                GROUND_Y,
                near_z
            ),
            Vector3(
                x,
                GROUND_Y,
                far_z
            )
        )

        x += spacing

    z = near_z
    while z <= far_z + EPSILON:
        add_line(
            Vector3(
                -half_width,
                GROUND_Y,
                z
            ),
            Vector3(
                half_width,
                GROUND_Y,
                z
            )
        )

        z += spacing

    return WireframeModel(
        name="Ground Grid",
        vertices=vertices,
        edges=edges,
        position=Vector3(),
        colour=DIM_VECTOR_COLOUR,
        line_width=1,
        distance_fade=False,
        maximum_render_distance=MAX_RENDER_DISTANCE
    )



def create_mountain_range_model(
        distance=MOUNTAIN_DISTANCE,
        span=MOUNTAIN_SPAN,
        segments=MOUNTAIN_SEGMENTS,
        minimum_height=MOUNTAIN_MIN_HEIGHT,
        maximum_height=MOUNTAIN_MAX_HEIGHT,
        seed=MOUNTAIN_SEED
):
    """
    Create a deterministic distant mountain range.

    A local random-number generator is used so that creating the
    mountain range does not alter Python's global random state.
    """
    if distance <= 0:
        raise ValueError(
            "Mountain distance must be positive"
        )

    if span <= 0:
        raise ValueError(
            "Mountain span must be positive"
        )

    if segments < 2:
        raise ValueError(
            "Mountain range requires at least two segments"
        )

    if maximum_height < minimum_height:
        raise ValueError(
            "Maximum mountain height cannot be below minimum height"
        )

    generator = random.Random(
        seed
    )

    vertices = []
    edges = []

    left_edge = -span / 2.0
    segment_width = span / segments

    for index in range(segments + 1):
        x = (
            left_edge +
            index * segment_width
        )

        if index == 0 or index == segments:
            height = minimum_height
        else:
            base_height = generator.uniform(
                minimum_height,
                maximum_height
            )

            wave_height = (
                math.sin(index * 0.75) *
                2.5
            )

            height = max(
                minimum_height,
                base_height + wave_height
            )

        vertices.append(
            Vector3(
                x,
                height,
                distance
            )
        )

    for index in range(segments):
        edges.append(
            (index, index + 1)
        )

    # Add occasional lines from peaks to the ground. These give the
    # mountain range the faceted vector appearance of the arcade game.
    for index in range(
            2,
            segments,
            3
    ):
        ground_index = len(vertices)

        vertices.append(
            Vector3(
                vertices[index].x,
                GROUND_Y,
                distance
            )
        )

        edges.append(
            (index, ground_index)
        )

    return WireframeModel(
        name="Mountain Range",
        vertices=vertices,
        edges=edges,
        position=Vector3(),
        colour=DIM_VECTOR_COLOUR,
        line_width=1,
        distance_fade=False,
        maximum_render_distance=MAX_RENDER_DISTANCE
    )

def create_rock_model(
        position=None,
        width=3.0,
        height=2.0,
        depth=2.5,
        colour=VECTOR_COLOUR
):
    """
    Create an irregular low-poly battlefield rock.
    """
    if position is None:
        position = Vector3()

    half_width = width / 2.0
    half_depth = depth / 2.0

    vertices = [
        Vector3(
            -half_width,
            0.0,
            -half_depth
        ),
        Vector3(
            half_width * 0.8,
            0.0,
            -half_depth
        ),
        Vector3(
            half_width,
            0.0,
            half_depth * 0.7
        ),
        Vector3(
            -half_width * 0.7,
            0.0,
            half_depth
        ),
        Vector3(
            -half_width * 0.45,
            height,
            -half_depth * 0.25
        ),
        Vector3(
            half_width * 0.35,
            height * 0.8,
            0.0
        ),
        Vector3(
            0.0,
            height * 0.65,
            half_depth * 0.45
        ),
    ]

    edges = [
        (0, 1),
        (1, 2),
        (2, 3),
        (3, 0),
        (0, 4),
        (1, 5),
        (2, 6),
        (3, 6),
        (4, 5),
        (5, 6),
        (6, 4),
    ]

    return WireframeModel(
        name="Rock",
        vertices=vertices,
        edges=edges,
        position=position,
        colour=colour,
        line_width=2
    )

def create_projectile_model(
        position=None,
        direction=None,
        radius=PROJECTILE_RADIUS,
        length=PROJECTILE_LENGTH,
        colour=PROJECTILE_COLOUR
):
    """
    Create a small wireframe projectile aligned with its direction.

    The projectile model is created along the local positive-Z axis,
    then rotated to match the supplied world-space direction.
    """
    if position is None:
        position = Vector3()

    if direction is None:
        direction = Vector3(
            0.0,
            0.0,
            1.0
        )

    direction = direction.normalized()

    if direction.magnitude() < EPSILON:
        direction = Vector3(
            0.0,
            0.0,
            1.0
        )

    half_length = length / 2.0

    vertices = [
        Vector3(
            0.0,
            0.0,
            -half_length
        ),
        Vector3(
            0.0,
            0.0,
            half_length
        ),
        Vector3(
            -radius,
            0.0,
            0.0
        ),
        Vector3(
            radius,
            0.0,
            0.0
        ),
        Vector3(
            0.0,
            -radius,
            0.0
        ),
        Vector3(
            0.0,
            radius,
            0.0
        ),
    ]

    edges = [
        (0, 1),
        (2, 3),
        (4, 5),
        (0, 2),
        (0, 3),
        (0, 4),
        (0, 5),
        (1, 2),
        (1, 3),
        (1, 4),
        (1, 5),
    ]

    heading = math.degrees(
        math.atan2(
            direction.x,
            direction.z
        )
    )

    horizontal_length = math.sqrt(
        direction.x * direction.x +
        direction.z * direction.z
    )

    pitch = -math.degrees(
        math.atan2(
            direction.y,
            horizontal_length
        )
    )

    return WireframeModel(
        name="Projectile",
        vertices=vertices,
        edges=edges,
        position=position.copy(),
        rotation=Vector3(
            pitch,
            heading,
            0.0
        ),
        colour=colour,
        line_width=2,
        distance_fade=False,
        maximum_render_distance=MAX_RENDER_DISTANCE
    )

def create_enemy_tank_model(
        position=None,
        heading=0.0,
        colour=ENEMY_COLOUR
):
    """
    Create a complete Battlezone-style enemy tank model.

    The hull, turret, tracks, and gun barrel are combined into one
    WireframeModel so the existing renderer can draw the tank.
    """
    if position is None:
        position = Vector3()

    vertices = []
    edges = []

    def add_box(
            centre_x,
            centre_y,
            centre_z,
            width,
            height,
            length
    ):
        """
        Add a rectangular box and return its eight vertex indices.
        """
        half_width = width / 2.0
        half_height = height / 2.0
        half_length = length / 2.0

        first_index = len(vertices)

        vertices.extend([
            Vector3(
                centre_x - half_width,
                centre_y - half_height,
                centre_z - half_length
            ),
            Vector3(
                centre_x + half_width,
                centre_y - half_height,
                centre_z - half_length
            ),
            Vector3(
                centre_x + half_width,
                centre_y - half_height,
                centre_z + half_length
            ),
            Vector3(
                centre_x - half_width,
                centre_y - half_height,
                centre_z + half_length
            ),
            Vector3(
                centre_x - half_width,
                centre_y + half_height,
                centre_z - half_length
            ),
            Vector3(
                centre_x + half_width,
                centre_y + half_height,
                centre_z - half_length
            ),
            Vector3(
                centre_x + half_width,
                centre_y + half_height,
                centre_z + half_length
            ),
            Vector3(
                centre_x - half_width,
                centre_y + half_height,
                centre_z + half_length
            ),
        ])

        local_edges = [
            (0, 1),
            (1, 2),
            (2, 3),
            (3, 0),

            (4, 5),
            (5, 6),
            (6, 7),
            (7, 4),

            (0, 4),
            (1, 5),
            (2, 6),
            (3, 7),
        ]

        for start, end in local_edges:
            edges.append(
                (
                    first_index + start,
                    first_index + end
                )
            )

        return [
            first_index + index
            for index in range(8)
        ]

    # Main hull.
    hull_centre_y = (
        ENEMY_TANK_HEIGHT * 0.35
    )

    add_box(
        0.0,
        hull_centre_y,
        0.0,
        ENEMY_TANK_WIDTH,
        ENEMY_TANK_HEIGHT * 0.7,
        ENEMY_TANK_LENGTH
    )

    # Left and right tracks.
    track_width = 0.45
    track_height = 0.5

    add_box(
        -ENEMY_TANK_WIDTH * 0.55,
        track_height / 2.0,
        0.0,
        track_width,
        track_height,
        ENEMY_TANK_LENGTH * 1.08
    )

    add_box(
        ENEMY_TANK_WIDTH * 0.55,
        track_height / 2.0,
        0.0,
        track_width,
        track_height,
        ENEMY_TANK_LENGTH * 1.08
    )

    # Turret.
    turret_centre_y = (
        ENEMY_TANK_HEIGHT * 0.88
    )

    add_box(
        0.0,
        turret_centre_y,
        0.25,
        ENEMY_TURRET_WIDTH,
        ENEMY_TURRET_HEIGHT,
        ENEMY_TURRET_LENGTH
    )

    # Gun barrel points along local positive Z.
    gun_base_index = len(vertices)

    gun_y = (
        turret_centre_y +
        ENEMY_TURRET_HEIGHT * 0.1
    )

    gun_start_z = (
        ENEMY_TURRET_LENGTH / 2.0
    )

    gun_end_z = (
        gun_start_z +
        ENEMY_GUN_LENGTH
    )

    barrel_radius = 0.12

    vertices.extend([
        Vector3(
            -barrel_radius,
            gun_y,
            gun_start_z
        ),
        Vector3(
            barrel_radius,
            gun_y,
            gun_start_z
        ),
        Vector3(
            -barrel_radius,
            gun_y,
            gun_end_z
        ),
        Vector3(
            barrel_radius,
            gun_y,
            gun_end_z
        ),
        Vector3(
            0.0,
            gun_y - barrel_radius,
            gun_end_z
        ),
        Vector3(
            0.0,
            gun_y + barrel_radius,
            gun_end_z
        ),
    ])

    edges.extend([
        (
            gun_base_index,
            gun_base_index + 2
        ),
        (
            gun_base_index + 1,
            gun_base_index + 3
        ),
        (
            gun_base_index,
            gun_base_index + 1
        ),
        (
            gun_base_index + 2,
            gun_base_index + 3
        ),
        (
            gun_base_index + 4,
            gun_base_index + 5
        ),
    ])

    return WireframeModel(
        name="Enemy Tank",
        vertices=vertices,
        edges=edges,
        position=position.copy(),
        rotation=Vector3(
            0.0,
            heading,
            0.0
        ),
        colour=colour,
        line_width=2,
        distance_fade=True,
        maximum_render_distance=MAX_RENDER_DISTANCE
    )


def configure_world_colliders(world):
    """
    Configure battlefield collision bounds.

    Procedural scenery with an existing collider keeps that collider.
    Fixed scenery receives a collider here.
    """
    solid_names = {
        "Cube",
        "Pyramid",
        "Rock",
    }

    non_solid_names = {
        "Ground Grid",
        "Mountain Range",
        "Marker",
    }

    for model in world.models:
        if model.name in solid_names:
            already_configured = (
                model.is_solid
                and
                model.collision_radius >
                EPSILON
            )

            if not already_configured:
                model.configure_collision_from_vertices()

                if model.name == "Rock":
                    model.collision_radius *= (
                        ROCK_COLLISION_SCALE
                    )

        elif model.name in non_solid_names:
            model.disable_collision()

        else:
            model.disable_collision()


def create_impact_model(
        position,
        colour=IMPACT_COLOUR
):
    size = IMPACT_INITIAL_SIZE

    vertices = [
        Vector3(),
        Vector3(size, 0.0, 0.0),
        Vector3(-size, 0.0, 0.0),
        Vector3(0.0, size, 0.0),
        Vector3(0.0, -size, 0.0),
        Vector3(0.0, 0.0, size),
        Vector3(0.0, 0.0, -size),
    ]

    edges = [
        (0, 1),
        (0, 2),
        (0, 3),
        (0, 4),
        (0, 5),
        (0, 6),
    ]

    return WireframeModel(
        name="Impact",
        vertices=vertices,
        edges=edges,
        position=position.copy(),
        colour=colour,
        line_width=2,
        distance_fade=False,
        maximum_render_distance=MAX_RENDER_DISTANCE
    )

# ============================================================
# PLAYER TANK
# ============================================================

@dataclass
class PlayerTank:
    """
    The player's tank position and movement state.

    The tank moves across the X/Z ground plane.
    """

    position: Vector3 = field(
        default_factory=Vector3
    )

    heading: float = 0.0

    move_speed: float = PLAYER_MOVE_SPEED
    reverse_speed: float = PLAYER_REVERSE_SPEED
    turn_speed: float = PLAYER_TURN_SPEED

    def forward_vector(self):
        """
        Return the horizontal direction in which the tank faces.

        Heading 0 means forward along positive Z.
        Heading 90 means forward along positive X.
        """

        angle = math.radians(
            self.heading
        )

        return Vector3(
            math.sin(angle),
            0.0,
            math.cos(angle)
        )

    def move_forward(self, delta_time):

        distance = (
            self.move_speed *
            delta_time
        )

        movement = (
            self.forward_vector() *
            distance
        )

        self.position = (
            self.position +
            movement
        )

    def move_backward(self, delta_time):

        distance = (
            self.reverse_speed *
            delta_time
        )

        movement = (
            self.forward_vector() *
            distance
        )

        self.position = (
            self.position -
            movement
        )

    def turn_left(self, delta_time):

        self.heading -= (
            self.turn_speed *
            delta_time
        )

        self.heading = normalize_angle(
            self.heading
        )

    def turn_right(self, delta_time):

        self.heading += (
            self.turn_speed *
            delta_time
        )

        self.heading = normalize_angle(
            self.heading
        )

    def reset(self):

        self.position = Vector3()
        self.heading = 0.0


# ============================================================
# PROJECTILE
# ============================================================

@dataclass
class Projectile:
    """
    A projectile travelling through world space.

    Stage 8 records projectile ownership so player shots cannot
    damage the player and enemy shots cannot damage enemies.
    """

    position: Vector3
    direction: Vector3

    speed: float = PROJECTILE_SPEED
    lifetime: float = PROJECTILE_LIFETIME

    owner: str = PROJECTILE_OWNER_PLAYER
    colour: str = PROJECTILE_COLOUR

    age: float = 0.0
    active: bool = True

    model: WireframeModel = field(
        init=False
    )

    previous_position: Vector3 = field(
        init=False
    )

    def __post_init__(self):
        self.position = self.position.copy()
        
        self.previous_position = (
            self.position.copy()
        )

        self.direction = (
            self.direction.normalized()
        )

        if self.direction.magnitude() < EPSILON:
            self.direction = Vector3(
                0.0,
                0.0,
                1.0
            )

        valid_owners = {
            PROJECTILE_OWNER_PLAYER,
            PROJECTILE_OWNER_ENEMY,
        }

        if self.owner not in valid_owners:
            raise ValueError(
                f"Unknown projectile owner: {self.owner}"
            )

        self.model = create_projectile_model(
            position=self.position,
            direction=self.direction,
            colour=self.colour
        )

    def update(self, delta_time):
        if not self.active:
            return

        if delta_time <= 0.0:
            return

        self.previous_position = (
            self.position.copy()
        )

        movement = (
            self.direction *
            self.speed *
            delta_time
        )

        self.position = (
            self.position +
            movement
        )

        self.age += delta_time

        self.model.position = (
            self.position.copy()
        )

        if self.age >= self.lifetime:
            self.active = False

    def remaining_lifetime(self):
        return max(
            0.0,
            self.lifetime - self.age
        )

    def expire(self):
        self.active = False

    def belongs_to_player(self):
        return (
            self.owner ==
            PROJECTILE_OWNER_PLAYER
        )

    def belongs_to_enemy(self):
        return (
            self.owner ==
            PROJECTILE_OWNER_ENEMY
        )



# ============================================================
# PLAYER WEAPON
# ============================================================

class PlayerWeapon:
    """
    Manages player projectiles and the firing cooldown.
    """

    def __init__(
            self,
            cooldown=PLAYER_FIRE_COOLDOWN
    ):
        self.cooldown = cooldown
        self.cooldown_remaining = 0.0

        self.projectiles = []

        self.shots_fired = 0

        self.muzzle_flash_remaining = 0.0

    def can_fire(self):
        return (
            self.cooldown_remaining <= EPSILON
        )

    def calculate_muzzle_position(self, player):
        """
        Return the muzzle position in world coordinates.
        """
        forward = player.forward_vector()

        return Vector3(
            player.position.x,
            player.position.y +
            PLAYER_MUZZLE_HEIGHT,
            player.position.z
        ) + (
            forward *
            PLAYER_MUZZLE_DISTANCE
        )

    def fire(self, player):
        """
        Fire one projectile if the cooldown has elapsed.

        Returns the new Projectile, or None when the weapon is
        still cooling down.
        """
        if not self.can_fire():
            return None

        direction = (
            player.forward_vector()
        )

        muzzle_position = (
            self.calculate_muzzle_position(
                player
            )
        )

        projectile = Projectile(
            position=muzzle_position,
            direction=direction,
            owner=PROJECTILE_OWNER_PLAYER,
            colour=PROJECTILE_COLOUR
        )

        self.projectiles.append(
            projectile
        )

        self.cooldown_remaining = (
            self.cooldown
        )

        self.muzzle_flash_remaining = (
            MUZZLE_FLASH_DURATION
        )

        self.shots_fired += 1

        return projectile

    def update(self, delta_time):
        """
        Update cooldowns and all active projectiles.
        """
        if delta_time < 0.0:
            return

        self.cooldown_remaining = max(
            0.0,
            self.cooldown_remaining -
            delta_time
        )

        self.muzzle_flash_remaining = max(
            0.0,
            self.muzzle_flash_remaining -
            delta_time
        )

        for projectile in self.projectiles:
            projectile.update(
                delta_time
            )

        self.remove_inactive_projectiles()

    def remove_inactive_projectiles(self):
        self.projectiles = [
            projectile
            for projectile in self.projectiles
            if projectile.active
        ]

    def active_projectiles(self):
        return [
            projectile
            for projectile in self.projectiles
            if projectile.active
        ]

    def projectile_models(self):
        return [
            projectile.model
            for projectile
            in self.active_projectiles()
        ]

    def muzzle_flash_active(self):
        return (
            self.muzzle_flash_remaining >
            EPSILON
        )

    def reset(self):
        self.projectiles.clear()

        self.cooldown_remaining = 0.0
        self.muzzle_flash_remaining = 0.0

        self.shots_fired = 0


# ============================================================
# PLAYER COMBAT STATE
# ============================================================

class PlayerCombatState:
    """
    Store player health, score, hit protection, and hit effects.
    """

    def __init__(
            self,
            maximum_health=PLAYER_MAX_HEALTH
    ):
        self.maximum_health = maximum_health
        self.health = maximum_health

        self.score = 0

        self.invulnerability_remaining = 0.0
        self.hit_flash_remaining = 0.0

    def is_alive(self):
        return self.health > 0

    def is_invulnerable(self):
        return (
            self.invulnerability_remaining >
            EPSILON
        )

    def take_damage(self, amount=1):
        """
        Inflict damage unless temporary protection is active.

        Return True when damage was applied.
        """
        if amount <= 0:
            return False

        if not self.is_alive():
            return False

        if self.is_invulnerable():
            return False

        self.health = max(
            0,
            self.health - amount
        )

        self.invulnerability_remaining = (
            PLAYER_INVULNERABILITY_DURATION
        )

        self.hit_flash_remaining = (
            PLAYER_HIT_FLASH_DURATION
        )

        return True

    def add_score(self, amount):
        if amount > 0:
            self.score += amount

    def update(self, delta_time):
        if delta_time <= 0.0:
            return

        self.invulnerability_remaining = max(
            0.0,
            self.invulnerability_remaining -
            delta_time
        )

        self.hit_flash_remaining = max(
            0.0,
            self.hit_flash_remaining -
            delta_time
        )

    def hit_flash_active(self):
        return (
            self.hit_flash_remaining >
            EPSILON
        )

    def reset(self):
        self.health = self.maximum_health
        self.score = 0

        self.invulnerability_remaining = 0.0
        self.hit_flash_remaining = 0.0


# ============================================================
# EXPLOSION
# ============================================================

@dataclass
class Explosion:
    position: Vector3

    duration: float = EXPLOSION_DURATION
    age: float = 0.0
    active: bool = True

    model: WireframeModel = field(
        init=False
    )

    def __post_init__(self):
        self.position = self.position.copy()

        self.model = create_explosion_model(
            position=self.position
        )

    def update(self, delta_time):
        if not self.active:
            return

        if delta_time <= 0.0:
            return

        self.age += delta_time

        size = (
            EXPLOSION_INITIAL_SIZE +
            EXPLOSION_EXPANSION_SPEED *
            self.age
        )

        self.model.scale = Vector3(
            size,
            size,
            size
        )

        brightness = clamp(
            1.0 -
            self.age / self.duration,
            0.0,
            1.0
        )

        self.model.colour = scale_colour(
            EXPLOSION_COLOUR,
            brightness
        )

        if self.age >= self.duration:
            self.active = False


# ============================================================
# IMPACT EFFECT
# ============================================================

@dataclass
class ImpactEffect:
    position: Vector3

    duration: float = IMPACT_DURATION
    age: float = 0.0
    active: bool = True

    model: WireframeModel = field(
        init=False
    )

    def __post_init__(self):
        self.position = self.position.copy()

        self.model = create_impact_model(
            self.position
        )

    def update(self, delta_time):
        if not self.active:
            return

        if delta_time <= 0.0:
            return

        self.age += delta_time

        size = (
            1.0 +
            IMPACT_EXPANSION_SPEED *
            self.age
        )

        self.model.scale = Vector3(
            size,
            size,
            size
        )

        brightness = clamp(
            1.0 -
            self.age / self.duration,
            0.0,
            1.0
        )

        self.model.colour = scale_colour(
            IMPACT_COLOUR,
            brightness
        )

        if self.age >= self.duration:
            self.active = False


# ============================================================
# ENEMY TANK
# ============================================================

@dataclass
class EnemyTank:
    position: Vector3
    patrol_points: list = field(
        default_factory=list
    )

    heading: float = 0.0

    move_speed: float = ENEMY_MOVE_SPEED
    turn_speed: float = ENEMY_TURN_SPEED

    active: bool = True
    waypoint_index: int = 0

    state: str = ENEMY_STATE_PATROL

    detection_range: float = ENEMY_DETECTION_RANGE
    disengage_range: float = ENEMY_DISENGAGE_RANGE
    attack_range: float = ENEMY_ATTACK_RANGE
    field_of_view: float = ENEMY_FIELD_OF_VIEW

    maximum_health: int = ENEMY_MAX_HEALTH
    health: int = ENEMY_MAX_HEALTH

    fire_cooldown_remaining: float = 0.0
    respawn_time_remaining: float = 0.0

    last_known_player_position: object = None
    search_time_remaining: float = 0.0
    
    previous_state: str = ENEMY_STATE_PATROL

    avoidance_heading: float = 0.0
    avoidance_time_remaining: float = 0.0

    blocked_last_frame: bool = False

    model: WireframeModel = field(
        init=False
    )
    automatic_respawn: bool = True

    def __post_init__(self):
        self.spawn_position = (
            self.position.copy()
        )

        self.spawn_heading = (
            normalize_angle(
                self.heading
            )
        )

        self.position = self.position.copy()
        self.position.y = GROUND_Y

        self.patrol_points = [
            point.copy()
            for point in self.patrol_points
        ]

        self.heading = normalize_angle(
            self.heading
        )

        self.set_state(
            self.state
        )

        self.model = create_enemy_tank_model(
            position=self.position,
            heading=self.heading,
            colour=self.colour_for_state()
        )

    def forward_vector(self):
        angle = math.radians(
            self.heading
        )

        return Vector3(
            math.sin(angle),
            0.0,
            math.cos(angle)
        )

    def finish_avoidance(self):
        """
        Return to the AI state active before avoidance.
        """
        return_state = self.previous_state

        if return_state == ENEMY_STATE_AVOID:
            return_state = ENEMY_STATE_PATROL

        self.avoidance_time_remaining = 0.0
        self.avoidance_heading = self.heading
        self.blocked_last_frame = False

        self.set_state(
            return_state
        )


    def face_heading(
            self,
            target_heading,
            delta_time,
            turn_multiplier=1.0
    ):
        """
        Turn gradually towards a heading.
        """
        maximum_turn = (
            self.turn_speed *
            turn_multiplier *
            delta_time
        )

        self.heading = move_angle_towards(
            self.heading,
            target_heading,
            maximum_turn
        )

    def move_towards_with_avoidance(
            self,
            target,
            delta_time,
            solid_models,
            enemies,
            player_position,
            speed_multiplier=1.0
    ):
        """
        Turn and move towards a target while predicting obstacles.
        """
        desired_heading = heading_to_position(
            self.position,
            target
        )

        chosen_heading = (
            self.choose_avoidance_heading(
                desired_heading,
                solid_models,
                enemies,
                player_position
            )
        )

        if chosen_heading is None:
            # No route is currently clear. Turn sharply so the tank
            # does not remain permanently pointed into the obstacle.
            recovery_heading = normalize_angle(
                self.heading +
                ENEMY_BLOCKED_TURN_ANGLE
            )

            self.begin_avoidance(
                recovery_heading
            )

            self.face_heading(
                recovery_heading,
                delta_time,
                ENEMY_AVOIDANCE_TURN_MULTIPLIER
            )

            self.blocked_last_frame = True

            return False

        if (
            absolute_heading_difference(
                chosen_heading,
                desired_heading
            ) >
            EPSILON
        ):
            self.begin_avoidance(
                chosen_heading
            )

        self.face_heading(
            chosen_heading,
            delta_time,
            (
                ENEMY_AVOIDANCE_TURN_MULTIPLIER
                if self.state ==
                ENEMY_STATE_AVOID
                else 1.0
            )
        )

        return self.move_with_collision(
            delta_time,
            solid_models,
            enemies,
            player_position,
            speed_multiplier
        )


    def move_with_collision(
            self,
            delta_time,
            solid_models,
            enemies,
            player_position,
            speed_multiplier=1.0
    ):
        """
        Attempt forward movement while respecting physical collision.

        If forward movement fails, try a short reverse movement. This
        prevents a tank remaining trapped against a collision circle.
        """
        proposed = self.proposed_position(
            delta_time,
            speed_multiplier
        )

        forward_is_clear = (
            candidate_position_is_clear(
                position=proposed,
                tank_radius=ENEMY_TANK_COLLISION_RADIUS,
                solid_models=solid_models,
                enemies=enemies,
                ignored_enemy=self,
                player_position=player_position
            )
        )

        if forward_is_clear:
            self.position = proposed
            self.position.y = GROUND_Y

            self.blocked_last_frame = False

            return True

        self.blocked_last_frame = True

        escaped = self.try_escape_reverse(
            solid_models,
            enemies,
            player_position
        )

        if escaped:
            # After reversing, turn away from the blocked direction.
            self.avoidance_heading = normalize_angle(
                self.heading +
                ENEMY_BLOCKED_TURN_ANGLE
            )

            return True

        return False
    
    

    def update_avoidance(
            self,
            delta_time,
            player_position,
            solid_models,
            enemies
    ):
        """
        Turn towards the temporary avoidance heading and attempt
        collision-safe movement.
        """
        self.avoidance_time_remaining = max(
            0.0,
            self.avoidance_time_remaining -
            delta_time
        )

        self.face_heading(
            self.avoidance_heading,
            delta_time,
            ENEMY_AVOIDANCE_TURN_MULTIPLIER
        )

        moved = self.move_with_collision(
            delta_time,
            solid_models,
            enemies,
            player_position
        )

        if not moved:
            # Alternate the recovery direction when both forward and
            # reverse movement are blocked.
            difference = shortest_angle_difference(
                self.heading,
                self.avoidance_heading
            )

            if difference >= 0.0:
                direction = -1.0
            else:
                direction = 1.0

            self.avoidance_heading = normalize_angle(
                self.heading +
                direction *
                ENEMY_BLOCKED_TURN_ANGLE
            )

            # Give the new direction a fresh recovery period.
            self.avoidance_time_remaining = (
                ENEMY_BLOCKED_RECOVERY_TIME
            )

            return

        if (
            self.avoidance_time_remaining <=
            EPSILON
        ):
            self.finish_avoidance()



    def begin_avoidance(
            self,
            avoidance_heading
    ):
        """
        Enter temporary avoidance state.
        """
        if self.state != ENEMY_STATE_AVOID:
            self.previous_state = self.state

        self.avoidance_heading = (
            normalize_angle(
                avoidance_heading
            )
        )

        self.avoidance_time_remaining = (
            ENEMY_BLOCKED_RECOVERY_TIME
        )

        self.set_state(
            ENEMY_STATE_AVOID
        )


    def choose_avoidance_heading(
            self,
            desired_heading,
            solid_models,
            enemies,
            player_position
    ):
        """
        Select the clearest heading nearest to the desired heading.

        The routine tries modest left/right deviations first, followed
        by wider recovery turns.
        """
        candidate_offsets = [
            0.0,
            -ENEMY_AVOIDANCE_ANGLE,
            ENEMY_AVOIDANCE_ANGLE,
            -ENEMY_BLOCKED_TURN_ANGLE,
            ENEMY_BLOCKED_TURN_ANGLE,
        ]

        clear_candidates = []

        for offset in candidate_offsets:
            candidate_heading = normalize_angle(
                desired_heading +
                offset
            )

            if not self.heading_is_clear(
                    candidate_heading,
                    solid_models,
                    enemies,
                    player_position
            ):
                continue

            heading_error = (
                absolute_heading_difference(
                    candidate_heading,
                    desired_heading
                )
            )

            clear_candidates.append(
                (
                    heading_error,
                    candidate_heading
                )
            )

        if not clear_candidates:
            return None

        clear_candidates.sort(
            key=lambda item: item[0]
        )

        return clear_candidates[0][1]

    def heading_is_clear(
            self,
            heading,
            solid_models,
            enemies,
            player_position
    ):
        """
        Test whether an avoidance heading is usable.

        Scenery is checked at full lookahead distance. Other tanks and
        the player are checked at the proposed next movement position,
        avoiding overly cautious deadlocks between nearby tanks.
        """
        lookahead = self.lookahead_position(
            heading
        )

        # Use the long lookahead only for static scenery.
        if tank_blocked_by_models(
                lookahead,
                ENEMY_TANK_COLLISION_RADIUS,
                solid_models
        ):
            return False

        # Use a short, one-frame prediction for moving tanks.
        short_distance = max(
            0.75,
            self.move_speed *
            MAX_DELTA_TIME *
            2.0
        )

        short_position = (
            position_from_heading(
                self.position,
                heading,
                short_distance
            )
        )

        if tank_blocked_by_enemies(
                short_position,
                ENEMY_TANK_COLLISION_RADIUS,
                enemies,
                ignored_enemy=self
        ):
            return False

        if (
            player_position is not None
            and
            tank_blocked_by_player(
                short_position,
                ENEMY_TANK_COLLISION_RADIUS,
                player_position
            )
        ):
            return False

        return True

    def lookahead_position(
            self,
            heading=None
    ):
        """
        Return a position ahead of the tank for obstacle prediction.
        """
        if heading is None:
            heading = self.heading

        return position_from_heading(
            self.position,
            heading,
            ENEMY_AVOIDANCE_LOOKAHEAD
        )

    def proposed_position(
            self,
            delta_time,
            speed_multiplier=1.0,
            heading=None
    ):
        """
        Calculate a proposed position without changing enemy state.
        """
        if heading is None:
            heading = self.heading

        distance = (
            self.move_speed *
            speed_multiplier *
            delta_time
        )

        proposed = position_from_heading(
            self.position,
            heading,
            distance
        )

        proposed.y = GROUND_Y

        return proposed

    def escape_position(self):
        """
        Return a short position behind the enemy.

        This lets a tank back out when it is touching or slightly
        overlapping a scenery collision bound.
        """
        reverse_heading = normalize_angle(
            self.heading +
            180.0
        )

        position = position_from_heading(
            self.position,
            reverse_heading,
            ENEMY_ESCAPE_REVERSE_DISTANCE
        )

        position.y = GROUND_Y

        return position

    def try_escape_reverse(
            self,
            solid_models,
            enemies,
            player_position
    ):
        """
        Try a short reverse escape.

        A tank already overlapping scenery may make an incremental
        reverse movement when that movement increases its separation
        from every overlapping collider.

        Scenery that was not already overlapping must remain clear.
        Other tanks and the player must also remain clear.
        """
        reverse_position = (
            self.escape_position()
        )

        # The reverse position must not overlap another enemy.
        if tank_blocked_by_enemies(
                position=reverse_position,
                tank_radius=(
                    ENEMY_TANK_COLLISION_RADIUS
                ),
                enemies=enemies,
                ignored_enemy=self
        ):
            return False

        # The reverse position must not overlap the player.
        if (
            player_position is not None
            and
            tank_blocked_by_player(
                position=reverse_position,
                tank_radius=(
                    ENEMY_TANK_COLLISION_RADIUS
                ),
                player_position=player_position
            )
        ):
            return False

        for model in solid_models:
            if not model.is_solid:
                continue

            combined_radius = (
                ENEMY_TANK_COLLISION_RADIUS +
                model.collision_radius
            )

            current_distance = (
                horizontal_distance(
                    self.position,
                    model.position
                )
            )

            proposed_distance = (
                horizontal_distance(
                    reverse_position,
                    model.position
                )
            )

            currently_overlapping = (
                current_distance <
                combined_radius
            )

            if currently_overlapping:
                # The tank may remain partly inside the collision
                # radius for this frame, but it must move farther
                # away from the collider.
                moving_away = (
                    proposed_distance >
                    current_distance +
                    EPSILON
                )

                if not moving_away:
                    return False

                # Do not apply the ordinary final-position test to
                # this model. Several small escape movements may be
                # needed before the overlap is completely cleared.
                continue

            # For scenery that was not already overlapping, both the
            # swept reverse path and final position must remain clear.
            collision = model_blocks_segment(
                start=self.position,
                end=reverse_position,
                model=model,
                extra_radius=(
                    ENEMY_TANK_COLLISION_RADIUS
                )
            )

            if collision is not None:
                return False

            if circles_overlap(
                    reverse_position,
                    ENEMY_TANK_COLLISION_RADIUS,
                    model.position,
                    model.collision_radius
            ):
                return False

        self.position = (
            reverse_position.copy()
        )

        self.position.y = GROUND_Y
        self.blocked_last_frame = False

        return True

    def current_waypoint(self):
        if not self.patrol_points:
            return None

        self.waypoint_index %= len(
            self.patrol_points
        )

        return self.patrol_points[
            self.waypoint_index
        ]

    def horizontal_distance_to(self, position):
        return horizontal_distance(
            self.position,
            position
        )

    def advance_waypoint(self):
        if not self.patrol_points:
            return

        self.waypoint_index = (
            self.waypoint_index + 1
        ) % len(self.patrol_points)

    def colour_for_state(self):
        """
        Return the wireframe colour for the current AI state.
        """
        colours = {
            ENEMY_STATE_PATROL:
                ENEMY_PATROL_COLOUR,

            ENEMY_STATE_CHASE:
                ENEMY_CHASE_COLOUR,

            ENEMY_STATE_AIM:
                ENEMY_AIM_COLOUR,

            ENEMY_STATE_SEARCH:
                ENEMY_SEARCH_COLOUR,

            ENEMY_STATE_AVOID:
                ENEMY_AVOID_COLOUR,
        }

        return colours.get(
            self.state,
            ENEMY_PATROL_COLOUR
        )

    def set_state(self, new_state):
        """
        Change the enemy AI state and update its model colour.
        """
        valid_states = {
            ENEMY_STATE_PATROL,
            ENEMY_STATE_CHASE,
            ENEMY_STATE_AIM,
            ENEMY_STATE_SEARCH,
            ENEMY_STATE_AVOID,
        }

        if new_state not in valid_states:
            raise ValueError(
                f"Unknown enemy state: {new_state}"
            )

        self.state = new_state

        if hasattr(self, "model"):
            self.model.colour = (
                self.colour_for_state()
            )

    def player_distance(self, player_position):
        return self.horizontal_distance_to(
            player_position
        )

    def player_heading(self, player_position):
        return heading_to_position(
            self.position,
            player_position
        )

    def player_in_field_of_view(
            self,
            player_position
    ):
        return position_within_field_of_view(
            self.position,
            self.heading,
            player_position,
            self.field_of_view
        )

    def can_detect_player(
            self,
            player_position
    ):
        return (
            self.player_distance(
                player_position
            ) <= self.detection_range
            and
            self.player_in_field_of_view(
                player_position
            )
        )

    def can_continue_tracking(
            self,
            player_position
    ):
        return (
            self.player_distance(
                player_position
            ) <= self.disengage_range
        )

    def is_aimed_at_player(
            self,
            player_position
    ):
        desired_heading = (
            self.player_heading(
                player_position
            )
        )

        difference = (
            absolute_heading_difference(
                self.heading,
                desired_heading
            )
        )

        return (
            difference <=
            ENEMY_AIM_TOLERANCE
        )

    def remember_player_position(
            self,
            player_position
    ):
        self.last_known_player_position = (
            player_position.copy()
        )

        self.last_known_player_position.y = (
            GROUND_Y
        )

    def face_towards(
            self,
            target,
            delta_time
    ):
        desired_heading = heading_to_position(
            self.position,
            target
        )

        self.face_heading(
            desired_heading,
            delta_time
        )

    def move_forward(
            self,
            delta_time,
            speed_multiplier=1.0
    ):
        movement = (
            self.forward_vector() *
            self.move_speed *
            speed_multiplier *
            delta_time
        )

        self.position = (
            self.position +
            movement
        )

        self.position.y = GROUND_Y

    def update_model(self):
        self.model.position = (
            self.position.copy()
        )

        self.model.rotation = Vector3(
            0.0,
            self.heading,
            0.0
        )

        self.model.colour = (
            self.colour_for_state()
        )

    def update_patrol(
            self,
            delta_time,
            player_position=None,
            solid_models=None,
            enemies=None
    ):
        """
        Follow the patrol route while avoiding scenery and tanks.

        An enemy already within the minimum player separation distance
        stops moving. This preserves the Stage 6 safety behaviour.
        """
        if solid_models is None:
            solid_models = []

        if enemies is None:
            enemies = []

        if (
            player_position is not None
            and
            self.can_detect_player(
                player_position
            )
        ):
            self.remember_player_position(
                player_position
            )

            self.set_state(
                ENEMY_STATE_CHASE
            )

            return

        waypoint = self.current_waypoint()

        if waypoint is None:
            return

        if (
            self.horizontal_distance_to(
                waypoint
            ) <= ENEMY_WAYPOINT_TOLERANCE
        ):
            self.advance_waypoint()

            waypoint = self.current_waypoint()

        if waypoint is None:
            return

        if player_position is None:
            # Preserve compatibility with earlier movement tests that
            # update an enemy without supplying a player position.
            self.face_towards(
                waypoint,
                delta_time
            )

            self.move_forward(
                delta_time
            )

            return

        # Preserve the original Stage 6 safety radius. An enemy that
        # is already near the player must not begin patrol movement.
        player_distance = (
            self.horizontal_distance_to(
                player_position
            )
        )

        if (
            player_distance <=
            ENEMY_MINIMUM_PLAYER_DISTANCE
        ):
            self.blocked_last_frame = True
            self.update_model()

            return

        self.move_towards_with_avoidance(
            target=waypoint,
            delta_time=delta_time,
            solid_models=solid_models,
            enemies=enemies,
            player_position=player_position
        )

    def update_chase(
            self,
            delta_time,
            player_position,
            solid_models=None,
            enemies=None
    ):
        if solid_models is None:
            solid_models = []

        if enemies is None:
            enemies = []

        player_distance = (
            self.player_distance(
                player_position
            )
        )

        if not self.can_continue_tracking(
                player_position
        ):
            self.set_state(
                ENEMY_STATE_SEARCH
            )

            self.search_time_remaining = (
                ENEMY_SEARCH_DURATION
            )

            return

        self.remember_player_position(
            player_position
        )

        self.face_towards(
            player_position,
            delta_time
        )

        if player_distance <= self.attack_range:
            self.set_state(
                ENEMY_STATE_AIM
            )

            return

        if (
            player_distance >
            ENEMY_MINIMUM_PLAYER_DISTANCE
        ):
            self.move_towards_with_avoidance(
                target=player_position,
                delta_time=delta_time,
                solid_models=solid_models,
                enemies=enemies,
                player_position=player_position,
                speed_multiplier=(
                    ENEMY_CHASE_SPEED_MULTIPLIER
                )
            )

    def update_aim(
            self,
            delta_time,
            player_position
    ):
        player_distance = (
            self.player_distance(
                player_position
            )
        )

        if not self.can_continue_tracking(
                player_position
        ):
            self.set_state(
                ENEMY_STATE_SEARCH
            )

            self.search_time_remaining = (
                ENEMY_SEARCH_DURATION
            )

            return

        self.remember_player_position(
            player_position
        )

        self.face_towards(
            player_position,
            delta_time
        )

        if player_distance > self.attack_range:
            self.set_state(
                ENEMY_STATE_CHASE
            )

    def update_search(
            self,
            delta_time,
            player_position,
            solid_models=None,
            enemies=None
    ):
        if solid_models is None:
            solid_models = []

        if enemies is None:
            enemies = []

        if self.can_detect_player(
                player_position
        ):
            self.remember_player_position(
                player_position
            )

            self.set_state(
                ENEMY_STATE_CHASE
            )

            return

        self.search_time_remaining = max(
            0.0,
            self.search_time_remaining -
            delta_time
        )

        if self.last_known_player_position is not None:
            distance_to_last_position = (
                self.horizontal_distance_to(
                    self.last_known_player_position
                )
            )

            if (
                distance_to_last_position >
                ENEMY_SEARCH_POSITION_TOLERANCE
            ):
                self.move_towards_with_avoidance(
                    target=(
                        self.last_known_player_position
                    ),
                    delta_time=delta_time,
                    solid_models=solid_models,
                    enemies=enemies,
                    player_position=player_position
                )

        if self.search_time_remaining <= EPSILON:
            self.last_known_player_position = None

            self.set_state(
                ENEMY_STATE_PATROL
            )

    def muzzle_position(self):
        return Vector3(
            self.position.x,
            ENEMY_TANK_HEIGHT,
            self.position.z
        ) + (
            self.forward_vector() *
            (
                ENEMY_TANK_LENGTH / 2.0 +
                ENEMY_GUN_LENGTH
            )
        )

    def can_fire(self, player_position):
        return (
            self.active
            and
            self.state == ENEMY_STATE_AIM
            and
            self.fire_cooldown_remaining <= EPSILON
            and
            self.is_aimed_at_player(
                player_position
            )
        )

    def create_projectile(
            self,
            player_position
    ):
        if not self.can_fire(
                player_position
        ):
            return None

        muzzle = self.muzzle_position()

        aim_position = Vector3(
            player_position.x,
            PLAYER_EYE_HEIGHT,
            player_position.z
        )

        direction = (
            aim_position -
            muzzle
        ).normalized()

        projectile = Projectile(
            position=muzzle,
            direction=direction,
            speed=ENEMY_PROJECTILE_SPEED,
            lifetime=ENEMY_PROJECTILE_LIFETIME,
            owner=PROJECTILE_OWNER_ENEMY,
            colour=ENEMY_PROJECTILE_COLOUR
        )

        self.fire_cooldown_remaining = (
            ENEMY_FIRE_COOLDOWN
        )

        return projectile

    def take_damage(self, amount=1):
        if not self.active:
            return False

        if amount <= 0:
            return False

        self.health = max(
            0,
            self.health - amount
        )

        if self.health == 0:
            self.destroy()

        return True

    def destroy(self):
        self.active = False

        self.respawn_time_remaining = (
            ENEMY_RESPAWN_DELAY
        )

    def respawn(self):
        self.position = (
            self.spawn_position.copy()
        )

        self.position.y = GROUND_Y

        self.heading = self.spawn_heading

        self.health = self.maximum_health
        self.active = True
        self.waypoint_index = 0

        self.fire_cooldown_remaining = 0.0
        self.respawn_time_remaining = 0.0

        self.last_known_player_position = None
        self.search_time_remaining = 0.0

        self.set_state(
            ENEMY_STATE_PATROL
        )

        self.update_model()

    def update_respawn(self, delta_time):
        if self.active:
            return

        self.respawn_time_remaining = max(
            0.0,
            self.respawn_time_remaining -
            delta_time
        )

        if self.respawn_time_remaining <= EPSILON:
            self.respawn()

    def update(
            self,
            delta_time,
            player_position=None,
            solid_models=None,
            enemies=None
    ):
        """
        Update AI, obstacle avoidance, movement, and model state.
        """
        if solid_models is None:
            solid_models = []

        if enemies is None:
            enemies = []

        if not self.active:
            if self.automatic_respawn:
                self.update_respawn(
                    delta_time
                )

            return

        self.fire_cooldown_remaining = max(
            0.0,
            self.fire_cooldown_remaining -
            delta_time
        )

        if delta_time <= 0.0:
            self.update_model()
            return

        if self.state == ENEMY_STATE_AVOID:
            if player_position is not None:
                self.update_avoidance(
                    delta_time,
                    player_position,
                    solid_models,
                    enemies
                )

        elif self.state == ENEMY_STATE_PATROL:
            self.update_patrol(
                delta_time,
                player_position,
                solid_models,
                enemies
            )

        elif player_position is not None:
            if self.state == ENEMY_STATE_CHASE:
                self.update_chase(
                    delta_time,
                    player_position,
                    solid_models,
                    enemies
                )

            elif self.state == ENEMY_STATE_AIM:
                self.update_aim(
                    delta_time,
                    player_position
                )

            elif self.state == ENEMY_STATE_SEARCH:
                self.update_search(
                    delta_time,
                    player_position,
                    solid_models,
                    enemies
                )

        self.update_model()

    def reset(
            self,
            position,
            heading=0.0
    ):
        self.spawn_position = position.copy()
        self.spawn_heading = normalize_angle(
            heading
        )

        self.position = self.spawn_position.copy()
        self.position.y = GROUND_Y
        self.heading = self.spawn_heading

        self.health = self.maximum_health
        self.active = True
        self.waypoint_index = 0

        self.fire_cooldown_remaining = 0.0
        self.respawn_time_remaining = 0.0

        self.last_known_player_position = None
        self.search_time_remaining = 0.0

        self.set_state(
            ENEMY_STATE_PATROL
        )

        self.update_model()



# ============================================================
# ENEMY MANAGER
# ============================================================

class EnemyManager:
    def __init__(self):
        self.enemies = []
        self.projectiles = []

        self.create_enemies()

    def create_enemies(self):
        # Keep your complete Stage 7 three-enemy list here.
        self.enemies = [
            EnemyTank(
                position=Vector3(
                    -24.0,
                    GROUND_Y,
                    22.0
                ),
                heading=90.0,
                patrol_points=[
                    Vector3(-14.0, GROUND_Y, 28.0),
                    Vector3(14.0, GROUND_Y, 28.0),
                    Vector3(14.0, GROUND_Y, 45.0),
                    Vector3(-14.0, GROUND_Y, 45.0),
                ]
            ),
            EnemyTank(
                position=Vector3(
                    18.0,
                    GROUND_Y,
                    58.0
                ),
                heading=180.0,
                patrol_points=[
                    Vector3(18.0, GROUND_Y, 58.0),
                    Vector3(4.0, GROUND_Y, 72.0),
                    Vector3(-16.0, GROUND_Y, 62.0),
                    Vector3(2.0, GROUND_Y, 50.0),
                ]
            ),
            EnemyTank(
                position=Vector3(
                    -22.0,
                    GROUND_Y,
                    92.0
                ),
                heading=45.0,
                patrol_points=[
                    Vector3(-22.0, GROUND_Y, 92.0),
                    Vector3(0.0, GROUND_Y, 108.0),
                    Vector3(22.0, GROUND_Y, 92.0),
                    Vector3(0.0, GROUND_Y, 80.0),
                ]
            ),
        ]


    def invalid_spawn_enemies(
            self,
            solid_models
    ):
        """
        Return enemies whose spawn positions overlap solid scenery.
        """
        return [
            enemy
            for enemy in self.enemies
            if not enemy_spawn_is_clear(
                enemy.spawn_position,
                solid_models
            )
        ]

    def update(
            self,
            delta_time,
            player_position,
            solid_models=None
    ):
        if solid_models is None:
            solid_models = []

        active_enemies = (
            self.active_enemies()
        )

        for enemy in self.enemies:
            enemy.update(
                delta_time,
                player_position,
                solid_models,
                active_enemies
            )

            projectile = (
                enemy.create_projectile(
                    player_position
                )
            )

            if projectile is not None:
                self.projectiles.append(
                    projectile
                )

        for projectile in self.projectiles:
            projectile.update(
                delta_time
            )

        self.remove_inactive_projectiles()


    def avoiding_enemies(self):
        return [
            enemy
            for enemy in self.active_enemies()
            if enemy.state ==
            ENEMY_STATE_AVOID
        ]

    def blocked_enemies(self):
        return [
            enemy
            for enemy in self.active_enemies()
            if enemy.blocked_last_frame
        ]


    def remove_inactive_projectiles(self):
        self.projectiles = [
            projectile
            for projectile in self.projectiles
            if projectile.active
        ]

    def active_enemies(self):
        return [
            enemy
            for enemy in self.enemies
            if enemy.active
        ]

    def enemy_models(self):
        return [
            enemy.model
            for enemy in self.active_enemies()
        ]

    def active_projectiles(self):
        return [
            projectile
            for projectile in self.projectiles
            if projectile.active
        ]

    def projectile_models(self):
        return [
            projectile.model
            for projectile
            in self.active_projectiles()
        ]

    def enemies_in_state(self, state):
        return [
            enemy
            for enemy in self.active_enemies()
            if enemy.state == state
        ]

    def alerted_enemies(self):
        alert_states = {
            ENEMY_STATE_CHASE,
            ENEMY_STATE_AIM,
            ENEMY_STATE_SEARCH,
        }

        return [
            enemy
            for enemy in self.active_enemies()
            if enemy.state in alert_states
        ]

    def aiming_enemies(self):
        return self.enemies_in_state(
            ENEMY_STATE_AIM
        )

    def player_detected(self):
        return (
            len(self.alerted_enemies()) > 0
        )

    def reset(self):
        self.projectiles.clear()
        self.create_enemies()



    def create_wave_enemies(
            self,
            generator,
            wave_number,
            player_position,
            solid_models
    ):
        """
        Replace all existing enemies with finite-life wave enemies.
        """
        self.projectiles.clear()

        self.enemies = generate_wave_enemies(
            generator,
            wave_number,
            player_position,
            solid_models
        )

        # Enforce finite-wave behaviour for every generated enemy.
        for enemy in self.enemies:
            enemy.automatic_respawn = False
            enemy.respawn_time_remaining = 0.0

    def living_enemy_count(self):
        return len(
            self.active_enemies()
        )

    def wave_defeated(self):
        return (
            len(self.active_enemies()) == 0
        )


# ============================================================
# COMBAT MANAGER
# ============================================================

class CombatManager:
    """
    Resolve swept projectile collisions against scenery, enemies,
    and the player.
    """

    def __init__(
            self,
            player,
            player_weapon,
            player_combat,
            enemy_manager,
            world=None
    ):
        """
        Create the combat manager.

        world is optional for compatibility with Stage 8 tests and
        standalone combat simulations. When no world is supplied, an
        empty collision world is created.
        """
        self.player = player
        self.player_weapon = player_weapon
        self.player_combat = player_combat
        self.enemy_manager = enemy_manager

        if world is None:
            world = BattlezoneWorld()

            # Earlier combat tests are intended to test tank hits
            # without scenery blocking them.
            for model in world.models:
                model.disable_collision()

        self.world = world

        self.explosions = []
        self.impacts = []

    def create_explosion(self, position):
        self.explosions.append(
            Explosion(
                position=position
            )
        )

    def create_impact(self, position):
        self.impacts.append(
            ImpactEffect(
                position=position
            )
        )

    def nearest_enemy_collision(
            self,
            projectile
    ):
        nearest = None

        for enemy in (
                self.enemy_manager.active_enemies()
        ):
            target_position = Vector3(
                enemy.position.x,
                ENEMY_TANK_HEIGHT * 0.55,
                enemy.position.z
            )

            collision = (
                segment_sphere_intersection(
                    projectile.previous_position,
                    projectile.position,
                    target_position,
                    ENEMY_COLLISION_RADIUS
                )
            )

            if collision is None:
                continue

            parameter, collision_point = (
                collision
            )

            if (
                nearest is None
                or
                parameter < nearest[0]
            ):
                nearest = (
                    parameter,
                    collision_point,
                    enemy
                )

        return nearest

    def player_collision(
            self,
            projectile
    ):
        target_position = Vector3(
            self.player.position.x,
            PLAYER_EYE_HEIGHT,
            self.player.position.z
        )

        collision = segment_sphere_intersection(
            projectile.previous_position,
            projectile.position,
            target_position,
            PLAYER_COLLISION_RADIUS
        )

        if collision is None:
            return None

        parameter, collision_point = collision

        return (
            parameter,
            collision_point
        )

    def scenery_collision(
            self,
            projectile
    ):
        return nearest_scenery_collision(
            projectile.previous_position,
            projectile.position,
            self.world.solid_models(),
            extra_radius=PROJECTILE_RADIUS
        )

    def resolve_player_projectiles(self):
        for projectile in (
                self.player_weapon.projectiles
        ):
            if not projectile.active:
                continue

            scenery_hit = self.scenery_collision(
                projectile
            )

            enemy_hit = self.nearest_enemy_collision(
                projectile
            )

            scenery_parameter = (
                scenery_hit[0]
                if scenery_hit is not None
                else None
            )

            enemy_parameter = (
                enemy_hit[0]
                if enemy_hit is not None
                else None
            )

            # Scenery wins when it is at the same distance or closer.
            if (
                scenery_parameter is not None
                and
                (
                    enemy_parameter is None
                    or
                    scenery_parameter <=
                    enemy_parameter
                )
            ):
                projectile.position = (
                    scenery_hit[1].copy()
                )

                projectile.model.position = (
                    projectile.position.copy()
                )

                projectile.expire()

                self.create_impact(
                    scenery_hit[1]
                )

                continue

            if enemy_hit is None:
                continue

            parameter, collision_point, enemy = (
                enemy_hit
            )

            projectile.position = (
                collision_point.copy()
            )

            projectile.model.position = (
                projectile.position.copy()
            )

            projectile.expire()

            enemy_was_destroyed = (
                enemy.health <= 1
            )

            damage_applied = (
                enemy.take_damage(
                    1
                )
            )

            if not damage_applied:
                continue

            if enemy_was_destroyed:
                self.player_combat.add_score(
                    ENEMY_DESTROY_SCORE
                )

                self.create_explosion(
                    enemy.position
                )

            else:
                self.player_combat.add_score(
                    ENEMY_HIT_SCORE
                )

                self.create_impact(
                    collision_point
                )

    def resolve_enemy_projectiles(self):
        for projectile in (
                self.enemy_manager.projectiles
        ):
            if not projectile.active:
                continue

            scenery_hit = self.scenery_collision(
                projectile
            )

            player_hit = self.player_collision(
                projectile
            )

            scenery_parameter = (
                scenery_hit[0]
                if scenery_hit is not None
                else None
            )

            player_parameter = (
                player_hit[0]
                if player_hit is not None
                else None
            )

            if (
                scenery_parameter is not None
                and
                (
                    player_parameter is None
                    or
                    scenery_parameter <=
                    player_parameter
                )
            ):
                projectile.position = (
                    scenery_hit[1].copy()
                )

                projectile.model.position = (
                    projectile.position.copy()
                )

                projectile.expire()

                self.create_impact(
                    scenery_hit[1]
                )

                continue

            if player_hit is None:
                continue

            collision_point = (
                player_hit[1]
            )

            projectile.position = (
                collision_point.copy()
            )

            projectile.model.position = (
                projectile.position.copy()
            )

            projectile.expire()

            damage_applied = (
                self.player_combat.take_damage(
                    1
                )
            )

            if damage_applied:
                self.create_explosion(
                    collision_point
                )

    def update_effects(self, delta_time):
        for explosion in self.explosions:
            explosion.update(
                delta_time
            )

        for impact in self.impacts:
            impact.update(
                delta_time
            )

        self.explosions = [
            explosion
            for explosion in self.explosions
            if explosion.active
        ]

        self.impacts = [
            impact
            for impact in self.impacts
            if impact.active
        ]

    def explosion_models(self):
        return [
            explosion.model
            for explosion in self.explosions
            if explosion.active
        ]

    def impact_models(self):
        return [
            impact.model
            for impact in self.impacts
            if impact.active
        ]

    def update(self, delta_time):
        self.resolve_player_projectiles()
        self.resolve_enemy_projectiles()

        self.update_effects(
            delta_time
        )

    def reset(self):
        self.explosions.clear()
        self.impacts.clear()



# ============================================================
# RADAR SYSTEM
# ============================================================

class RadarSystem:
    """
    Store Stage 10 radar visibility, range, and tactical contacts.
    """

    def __init__(self):
        self.visible = True

        self.range_index = (
            RADAR_DEFAULT_RANGE_INDEX
        )

    def current_range(self):
        return RADAR_RANGES[
            self.range_index
        ]

    def toggle_visibility(self):
        self.visible = not self.visible

        return self.visible

    def increase_range(self):
        self.range_index = min(
            len(RADAR_RANGES) - 1,
            self.range_index + 1
        )

        return self.current_range()

    def decrease_range(self):
        self.range_index = max(
            0,
            self.range_index - 1
        )

        return self.current_range()

    def cycle_range(self):
        self.range_index = (
            self.range_index + 1
        ) % len(RADAR_RANGES)

        return self.current_range()

    def enemy_contacts(
            self,
            player,
            enemy_manager,
            world
    ):
        """
        Return tactical information for active enemy contacts.
        """
        contacts = []

        radar_range = self.current_range()

        for enemy in (
                enemy_manager.active_enemies()
        ):
            radar_x, radar_y, distance, inside = (
                world_to_radar_coordinates(
                    player.position,
                    player.heading,
                    enemy.position,
                    radar_range,
                    RADAR_RADIUS
                )
            )

            sight_start = Vector3(
                player.position.x,
                LINE_OF_SIGHT_START_HEIGHT,
                player.position.z
            )

            sight_end = Vector3(
                enemy.position.x,
                LINE_OF_SIGHT_TARGET_HEIGHT,
                enemy.position.z
            )

            covered = scenery_blocks_line_of_sight(
                sight_start,
                sight_end,
                world.solid_models()
            )

            contacts.append({
                "enemy": enemy,
                "radar_x": radar_x,
                "radar_y": radar_y,
                "distance": distance,
                "inside_range": inside,
                "covered": covered,
                "colour": enemy_radar_colour(
                    enemy,
                    covered
                ),
            })

        return contacts

    def projectile_contacts(
            self,
            player,
            enemy_manager
    ):
        """
        Return active hostile projectile radar contacts.
        """
        contacts = []

        radar_range = self.current_range()

        for projectile in (
                enemy_manager.active_projectiles()
        ):
            radar_x, radar_y, distance, inside = (
                world_to_radar_coordinates(
                    player.position,
                    player.heading,
                    projectile.position,
                    radar_range,
                    RADAR_RADIUS
                )
            )

            threatening = (
                projectile_threatens_player(
                    projectile,
                    player.position
                )
            )

            contacts.append({
                "projectile": projectile,
                "radar_x": radar_x,
                "radar_y": radar_y,
                "distance": distance,
                "inside_range": inside,
                "threatening": threatening,
            })

        return contacts

    def incoming_projectiles(
            self,
            player,
            enemy_manager
    ):
        return [
            projectile
            for projectile
            in enemy_manager.active_projectiles()
            if projectile_threatens_player(
                projectile,
                player.position
            )
        ]

    def reset(self):
        self.visible = True

        self.range_index = (
            RADAR_DEFAULT_RANGE_INDEX
        )


# ============================================================
# STAGE 12 GAME SESSION
# ============================================================

class GameSession:
    """
    Manage lives, waves and high-level game states.
    """

    def __init__(self):
        self.state = GAME_STATE_PLAYING

        self.wave_number = 1
        self.lives = PLAYER_STARTING_LIVES

        self.state_timer = 0.0

        self.wave_bonus_awarded = False

    def is_playing(self):
        return (
            self.state ==
            GAME_STATE_PLAYING
        )

    def is_paused(self):
        return (
            self.state ==
            GAME_STATE_PAUSED
        )

    def toggle_pause(self):
        if self.state == GAME_STATE_PLAYING:
            self.state = GAME_STATE_PAUSED

        elif self.state == GAME_STATE_PAUSED:
            self.state = GAME_STATE_PLAYING

        return self.state

    def player_destroyed(self):
        if (
            self.state !=
            GAME_STATE_PLAYING
        ):
            return

        self.lives = max(
            0,
            self.lives - 1
        )

        if self.lives == 0:
            self.state = GAME_STATE_GAME_OVER
            self.state_timer = 0.0

        else:
            self.state = (
                GAME_STATE_PLAYER_DESTROYED
            )

            self.state_timer = (
                PLAYER_RESPAWN_DELAY
            )

    def begin_wave_complete(self):
        if (
            self.state !=
            GAME_STATE_PLAYING
        ):
            return

        self.state = (
            GAME_STATE_WAVE_COMPLETE
        )

        self.state_timer = (
            WAVE_COMPLETE_DELAY
        )

        self.wave_bonus_awarded = False

    def advance_wave(self):
        self.wave_number += 1

        self.state = GAME_STATE_PLAYING
        self.state_timer = 0.0

        self.wave_bonus_awarded = False

    def update_timer(self, delta_time):
        if delta_time <= 0.0:
            return

        self.state_timer = max(
            0.0,
            self.state_timer -
            delta_time
        )

    def reset(self):
        self.state = GAME_STATE_PLAYING

        self.wave_number = 1
        self.lives = PLAYER_STARTING_LIVES

        self.state_timer = 0.0
        self.wave_bonus_awarded = False


# ============================================================
# GAME WORLD
# ============================================================

class BattlezoneWorld:
    def __init__(self):
        self.models = []
        self.terrain_models = []
        self.scenery_models = []

        self.create_world()
        configure_world_colliders(
            self
        )

    def create_world(self):
        """
        Create the Stage 4 procedural battlefield.
        """
        self.terrain_models = [
            create_ground_grid_model(),
            create_mountain_range_model()
        ]

        self.scenery_models = [
            create_cube_model(
                position=Vector3(
                    -5.0,
                    1.5,
                    18.0
                ),
                size=3.0
            ),
            create_pyramid_model(
                position=Vector3(
                    5.0,
                    1.75,
                    22.0
                ),
                width=4.0,
                height=3.5,
                depth=4.0
            ),
            create_rock_model(
                position=Vector3(
                    -13.0,
                    0.0,
                    30.0
                ),
                width=4.5,
                height=2.5,
                depth=3.5
            ),
            create_cube_model(
                position=Vector3(
                    10.0,
                    1.25,
                    35.0
                ),
                size=2.5
            ),
            create_pyramid_model(
                position=Vector3(
                    -11.0,
                    2.0,
                    38.0
                ),
                width=5.0,
                height=4.0,
                depth=5.0
            ),
            create_rock_model(
                position=Vector3(
                    15.0,
                    0.0,
                    46.0
                ),
                width=5.0,
                height=3.0,
                depth=4.0
            ),
            create_cube_model(
                position=Vector3(
                    0.0,
                    2.0,
                    50.0
                ),
                size=4.0
            ),
            create_rock_model(
                position=Vector3(
                    -20.0,
                    0.0,
                    62.0
                ),
                width=6.0,
                height=3.5,
                depth=5.0
            ),
            create_pyramid_model(
                position=Vector3(
                    18.0,
                    2.5,
                    74.0
                ),
                width=6.0,
                height=5.0,
                depth=6.0
            ),
            create_cube_model(
                position=Vector3(
                    -4.0,
                    2.5,
                    88.0
                ),
                size=5.0
            ),
        ]

        marker_positions = [
            (-8, 10),
            (8, 10),
            (-12, 26),
            (12, 26),
            (-7, 44),
            (7, 44),
            (-15, 58),
            (15, 58),
            (-10, 80),
            (10, 80),
            (-18, 102),
            (18, 102),
        ]

        for x, z in marker_positions:
            self.scenery_models.append(
                create_marker_model(
                    position=Vector3(
                        x,
                        GROUND_Y,
                        z
                    )
                )
            )

        self.models = (
            self.terrain_models +
            self.scenery_models
        )

    def valid_models(self):
        return all(
            model.validate()
            for model in self.models
        )

    def model_named(self, name):
        for model in self.models:
            if model.name == name:
                return model

        return None

    def solid_models(self):
        return [
            model
            for model in self.models
            if model.is_solid
        ]

    def non_solid_models(self):
        return [
            model
            for model in self.models
            if not model.is_solid
        ]


    def rebuild_for_wave(
            self,
            wave_number,
            generator,
            player_position
    ):
        """
        Rebuild the battlefield for a deterministic wave.
        """
        self.terrain_models = [
            create_ground_grid_model(),
            create_mountain_range_model(
                seed=(
                    MOUNTAIN_SEED +
                    wave_number
                )
            )
        ]

        self.scenery_models = (
            generate_procedural_scenery(
                generator,
                wave_number,
                player_position
            )
        )

        self.models = (
            self.terrain_models +
            self.scenery_models
        )

        configure_world_colliders(
            self
        )


# ============================================================
# WIREFRAME RENDERER
# ============================================================

class WireframeRenderer:
    def __init__(
            self,
            canvas,
            camera,
            screen_width,
            screen_height
    ):
        self.canvas = canvas
        self.camera = camera
        self.screen_width = screen_width
        self.screen_height = screen_height

        self.models_culled = 0

    def line_distance_from_camera(
            self,
            point_a,
            point_b
    ):
        """
        Approximate a line's distance using its midpoint.
        The supplied points are in camera space.
        """
        midpoint = Vector3(
            (point_a.x + point_b.x) / 2.0,
            (point_a.y + point_b.y) / 2.0,
            (point_a.z + point_b.z) / 2.0
        )

        return midpoint.magnitude()

    def line_colour(
            self,
            model,
            point_a,
            point_b
    ):
        if not model.distance_fade:
            return model.colour

        distance = self.line_distance_from_camera(
            point_a,
            point_b
        )

        brightness = distance_brightness(
            distance
        )

        return scale_colour(
            model.colour,
            brightness
        )

    def render_model(self, model):
        if not model.is_within_render_distance(
                self.camera.position
        ):
            self.models_culled += 1
            return 0

        world_vertices = (
            model.transformed_vertices()
        )

        camera_vertices = [
            world_to_camera(
                vertex,
                self.camera
            )
            for vertex in world_vertices
        ]

        lines_drawn = 0

        for start_index, end_index in model.edges:
            point_a = camera_vertices[
                start_index
            ]

            point_b = camera_vertices[
                end_index
            ]

            clipped = clip_line_to_near_plane(
                point_a,
                point_b,
                self.camera.near_plane
            )

            if clipped is None:
                continue

            clipped_a, clipped_b = clipped

            screen_a = project_camera_point(
                clipped_a,
                self.screen_width,
                self.screen_height,
                self.camera.focal_length,
                self.camera.near_plane
            )

            screen_b = project_camera_point(
                clipped_b,
                self.screen_width,
                self.screen_height,
                self.camera.focal_length,
                self.camera.near_plane
            )

            if screen_a is None or screen_b is None:
                continue

            colour = self.line_colour(
                model,
                clipped_a,
                clipped_b
            )

            self.canvas.create_line(
                screen_a[0],
                screen_a[1],
                screen_b[0],
                screen_b[1],
                fill=colour,
                width=model.line_width
            )

            lines_drawn += 1

        return lines_drawn


# ============================================================
# STAGE 5 APPLICATION
# ============================================================

class BattlezoneStage12App:

    def __init__(self, root):
        self.root = root

        self.root.title(
            "Battlezone Clone - Stage 12"
        )

        self.root.resizable(
            False,
            False
        )

        self.canvas = tk.Canvas(
            root,
            width=SCREEN_WIDTH,
            height=SCREEN_HEIGHT,
            background=BACKGROUND_COLOUR,
            highlightthickness=0
        )

        self.canvas.pack()

        # Core player systems.
        self.player = PlayerTank()
        self.weapon = PlayerWeapon()
        self.player_combat = PlayerCombatState()

        # Create the battlefield before the combat manager because
        # Stage 9 combat requires the world's solid scenery.
        self.world = BattlezoneWorld()

        # Enemy systems.
        self.enemy_manager = EnemyManager()
        self.radar = RadarSystem()
        
        
        self.game_session = GameSession()        

        # CombatManager may now safely receive the existing world.
        self.combat_manager = CombatManager(
            player=self.player,
            player_weapon=self.weapon,
            player_combat=self.player_combat,
            enemy_manager=self.enemy_manager,
            world=self.world
        )

        # Camera and renderer.
        self.camera = Camera(
            position=Vector3(
                0.0,
                PLAYER_EYE_HEIGHT,
                0.0
            )
        )

        self.renderer = WireframeRenderer(
            self.canvas,
            self.camera,
            SCREEN_WIDTH,
            SCREEN_HEIGHT
        )

     

        self.keys_down = set()

        self.running = True
        self.has_keyboard_focus = False

        self.last_frame_time = (
            time.perf_counter()
        )

        self.lines_drawn = 0
        self.models_culled = 0
        self.frames_per_second = 0.0

        self.bind_controls()
        self.update_camera()

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.close
        )

        self.root.bind(
            "<FocusIn>",
            self.focus_received
        )

        self.root.bind(
            "<FocusOut>",
            self.focus_lost
        )

        self.canvas.bind(
            "<Button-1>",
            self.canvas_clicked
        )


        self.build_wave()

        # All attributes used by render() now exist, so it is
        # safe to start the game loop.
        self.update_frame()

        # Give Tkinter time to display the game window before
        # requesting keyboard focus.
        self.root.after(
            150,
            self.request_game_focus
        )

    def bind_controls(self):
        self.root.bind(
            "<KeyPress>",
            self.key_pressed
        )

        self.root.bind(
            "<KeyRelease>",
            self.key_released
        )

    def key_pressed(self, event):
        """
        Handle one-shot commands and record held movement keys.
        """
        key = event.keysym.lower()

        if key == "escape":
            self.close()
            return

        if key == "r":
            self.reset_player()
            return

        # P pauses or resumes the simulation.
        if key == "p":
            self.game_session.toggle_pause()

            # Clear held movement keys so the tank does not continue
            # moving when the game resumes.
            self.keys_down.clear()

            return

        # The player may only fire during active play.
        if key == "space":
            if (
                self.game_session.is_playing()
                and
                self.player_combat.is_alive()
            ):
                self.weapon.fire(
                    self.player
                )

            return

        if key == "tab":
            self.radar.toggle_visibility()
            return

        # Tkinter normally reports Page Up as Prior.
        if key in {
                "prior",
                "page_up"
        }:
            self.radar.increase_range()
            return

        # Tkinter normally reports Page Down as Next.
        if key in {
                "next",
                "page_down"
        }:
            self.radar.decrease_range()
            return

        # Movement keys are stored and processed every frame.
        if key in {
                "w",
                "s",
                "a",
                "d",
                "up",
                "down",
                "left",
                "right"
        }:
            self.keys_down.add(
                key
            )



    def respawn_player(self):
        self.player.reset()
        self.weapon.reset()

        self.enemy_manager.projectiles.clear()

        self.player_combat.health = (
            self.player_combat.maximum_health
        )

        self.player_combat.invulnerability_remaining = (
            PLAYER_RESPAWN_INVULNERABILITY
        )

        self.player_combat.hit_flash_remaining = 0.0

        self.game_session.state = (
            GAME_STATE_PLAYING
        )

        self.game_session.state_timer = 0.0

        self.keys_down.clear()
        self.update_camera()
        
        
        
    def update_game_state(
            self,
            delta_time
    ):
        state = self.game_session.state

        if state == GAME_STATE_PLAYING:
            if not self.player_combat.is_alive():
                self.game_session.player_destroyed()

                return

            if self.enemy_manager.wave_defeated():
                bonus = wave_completion_bonus(
                    self.game_session.wave_number
                )

                self.player_combat.add_score(
                    bonus
                )

                self.game_session.begin_wave_complete()

        elif state == GAME_STATE_PLAYER_DESTROYED:
            self.game_session.update_timer(
                delta_time
            )

            if (
                self.game_session.state_timer <=
                EPSILON
            ):
                self.respawn_player()

        elif state == GAME_STATE_WAVE_COMPLETE:
            self.game_session.update_timer(
                delta_time
            )

            if (
                self.game_session.state_timer <=
                EPSILON
            ):
                self.game_session.advance_wave()
                self.build_wave()        

    def build_wave(self):
        """
        Build a deterministic procedural battlefield and enemy set.
        """
        wave_number = (
            self.game_session.wave_number
        )

        generator = random.Random(
            STAGE12_BASE_SEED +
            wave_number
        )

        self.player.reset()
        self.weapon.reset()
        self.enemy_manager.projectiles.clear()
        self.combat_manager.reset()
        self.radar.reset()

        self.world.rebuild_for_wave(
            wave_number,
            generator,
            self.player.position
        )

        self.enemy_manager.create_wave_enemies(
            generator,
            wave_number,
            self.player.position,
            self.world.solid_models()
        )

        # CombatManager retains the same world object, which has
        # now been rebuilt.
        self.player_combat.health = (
            self.player_combat.maximum_health
        )

        self.player_combat.invulnerability_remaining = (
            PLAYER_RESPAWN_INVULNERABILITY
        )

        self.player_combat.hit_flash_remaining = 0.0

        self.keys_down.clear()
        self.update_camera()


    def key_released(self, event):
        """
        Remove released movement keys from the active-key set.
        """
        key = event.keysym.lower()

        self.keys_down.discard(
            key
        )

    def reset_player(self):
        """
        Restart the complete Stage 12 game from Wave 1.
        """
        self.game_session.reset()

        self.player.reset()
        self.weapon.reset()
        self.player_combat.reset()
        self.combat_manager.reset()
        self.radar.reset()

        self.keys_down.clear()

        # Rebuild Wave 1 using finite-life wave enemies.
        self.build_wave()

    def forward_pressed(self):

        return (
            "w" in self.keys_down or
            "up" in self.keys_down
        )

    def backward_pressed(self):

        return (
            "s" in self.keys_down or
            "down" in self.keys_down
        )

    def left_pressed(self):

        return (
            "a" in self.keys_down or
            "left" in self.keys_down
        )

    def right_pressed(self):

        return (
            "d" in self.keys_down or
            "right" in self.keys_down
        )

    def process_input(self, delta_time):
        """
        Apply player movement while preventing collisions with solid
        scenery and active enemy tanks.
        """
        original_position = (
            self.player.position.copy()
        )

        moving_forward = (
            "w" in self.keys_down
            or
            "up" in self.keys_down
        )

        moving_backward = (
            "s" in self.keys_down
            or
            "down" in self.keys_down
        )

        turning_left = (
            "a" in self.keys_down
            or
            "left" in self.keys_down
        )

        turning_right = (
            "d" in self.keys_down
            or
            "right" in self.keys_down
        )

        if moving_forward:
            self.player.move_forward(
                delta_time
            )

        if moving_backward:
            self.player.move_backward(
                delta_time
            )

        blocked_by_scenery = (
            tank_blocked_by_models(
                self.player.position,
                PLAYER_TANK_COLLISION_RADIUS,
                self.world.solid_models()
            )
        )

        blocked_by_enemy = (
            tank_blocked_by_enemies(
                self.player.position,
                PLAYER_TANK_COLLISION_RADIUS,
                self.enemy_manager.active_enemies()
            )
        )

        if (
            blocked_by_scenery
            or
            blocked_by_enemy
        ):
            self.player.position = (
                original_position
            )

        # Permit turning even when movement was rejected.
        if turning_left:
            self.player.turn_left(
                delta_time
            )

        if turning_right:
            self.player.turn_right(
                delta_time
            )

    def update_camera(self):
        """
        Place the camera at the player's eye position.
        """

        self.camera.position = Vector3(
            self.player.position.x,
            self.player.position.y +
            PLAYER_EYE_HEIGHT,
            self.player.position.z
        )

        self.camera.yaw = (
            self.player.heading
        )

        self.camera.pitch = 0.0
        self.camera.roll = 0.0

    def draw_horizon(self):
        """
        Draw only a faint horizon reference.
    
        The Stage 4 mountain model supplies the visible terrain
        silhouette, while this line ensures that the horizon remains
        readable when the player turns away from the mountain range.
        """
        horizon_y = SCREEN_HEIGHT / 2
    
        self.canvas.create_line(
            0,
            horizon_y,
            SCREEN_WIDTH,
            horizon_y,
            fill=scale_colour(
                DIM_VECTOR_COLOUR,
                0.55
            ),
            width=1
    )

    def draw_crosshair(self):
        """
        Draw the player's targeting reticle.

        Green:
            No enemy is currently aligned.

        White and bold:
            The player's aim is aligned with an enemy.

        Yellow and bold:
            The player's aim is aligned with an enemy that is also
            in the AIM state.
        """
        centre_x = SCREEN_WIDTH / 2
        centre_y = SCREEN_HEIGHT / 2

        target = self.targeted_enemy()

        target_locked = (
            target is not None
        )

        target_is_aiming = (
            target_locked
            and
            target.state ==
            ENEMY_STATE_AIM
        )

        if target_is_aiming:
            colour = TARGET_THREAT_COLOUR
            line_width = 5
            inner_gap = 7
            arm_length = 32
            centre_radius = 7

        elif target_locked:
            colour = TARGET_LOCK_COLOUR
            line_width = 4
            inner_gap = 7
            arm_length = 28
            centre_radius = 6

        else:
            colour = VECTOR_COLOUR
            line_width = 2
            inner_gap = 6
            arm_length = 20
            centre_radius = 4

        self.canvas.create_line(
            centre_x - arm_length,
            centre_y,
            centre_x - inner_gap,
            centre_y,
            fill=colour,
            width=line_width
        )

        self.canvas.create_line(
            centre_x + inner_gap,
            centre_y,
            centre_x + arm_length,
            centre_y,
            fill=colour,
            width=line_width
        )

        self.canvas.create_line(
            centre_x,
            centre_y - arm_length,
            centre_x,
            centre_y - inner_gap,
            fill=colour,
            width=line_width
        )

        self.canvas.create_line(
            centre_x,
            centre_y + inner_gap,
            centre_x,
            centre_y + arm_length,
            fill=colour,
            width=line_width
        )

        self.canvas.create_rectangle(
            centre_x - centre_radius,
            centre_y - centre_radius,
            centre_x + centre_radius,
            centre_y + centre_radius,
            outline=colour,
            width=line_width
        )

        if not target_locked:
            return

        bracket_size = 40
        bracket_length = 12
        bracket_width = max(
            3,
            line_width - 1
        )

        # Top-left.
        self.canvas.create_line(
            centre_x - bracket_size,
            centre_y - bracket_size,
            centre_x - bracket_size + bracket_length,
            centre_y - bracket_size,
            fill=colour,
            width=bracket_width
        )

        self.canvas.create_line(
            centre_x - bracket_size,
            centre_y - bracket_size,
            centre_x - bracket_size,
            centre_y - bracket_size + bracket_length,
            fill=colour,
            width=bracket_width
        )

        # Top-right.
        self.canvas.create_line(
            centre_x + bracket_size,
            centre_y - bracket_size,
            centre_x + bracket_size - bracket_length,
            centre_y - bracket_size,
            fill=colour,
            width=bracket_width
        )

        self.canvas.create_line(
            centre_x + bracket_size,
            centre_y - bracket_size,
            centre_x + bracket_size,
            centre_y - bracket_size + bracket_length,
            fill=colour,
            width=bracket_width
        )

        # Bottom-left.
        self.canvas.create_line(
            centre_x - bracket_size,
            centre_y + bracket_size,
            centre_x - bracket_size + bracket_length,
            centre_y + bracket_size,
            fill=colour,
            width=bracket_width
        )

        self.canvas.create_line(
            centre_x - bracket_size,
            centre_y + bracket_size,
            centre_x - bracket_size,
            centre_y + bracket_size - bracket_length,
            fill=colour,
            width=bracket_width
        )

        # Bottom-right.
        self.canvas.create_line(
            centre_x + bracket_size,
            centre_y + bracket_size,
            centre_x + bracket_size - bracket_length,
            centre_y + bracket_size,
            fill=colour,
            width=bracket_width
        )

        self.canvas.create_line(
            centre_x + bracket_size,
            centre_y + bracket_size,
            centre_x + bracket_size,
            centre_y + bracket_size - bracket_length,
            fill=colour,
            width=bracket_width
        )

        target_distance = horizontal_distance(
            self.player.position,
            target.position
        )

        self.canvas.create_text(
            centre_x,
            centre_y + 58,
            text=(
                f"TARGET "
                f"{target_distance:04.1f}"
            ),
            fill=colour,
            font=(
                "Courier New",
                10,
                "bold"
            )
        )


    def enemy_has_clear_shot(
            self,
            enemy
    ):
        """
        Return True when no solid scenery lies between the player's
        firing position and the enemy.
        """
        start = Vector3(
            self.player.position.x,
            LINE_OF_SIGHT_START_HEIGHT,
            self.player.position.z
        )

        end = Vector3(
            enemy.position.x,
            LINE_OF_SIGHT_TARGET_HEIGHT,
            enemy.position.z
        )

        return not scenery_blocks_line_of_sight(
            start,
            end,
            self.world.solid_models()
        )



    def draw_muzzle_flash(self):
        """
        Draw a brief screen-space muzzle flash around the crosshair.
        """
        if not self.weapon.muzzle_flash_active():
            return
    
        centre_x = SCREEN_WIDTH / 2
        centre_y = SCREEN_HEIGHT / 2
    
        progress = (
            self.weapon.muzzle_flash_remaining /
            MUZZLE_FLASH_DURATION
        )
    
        progress = clamp(
            progress,
            0.0,
            1.0
        )
    
        outer_size = (
            12 +
            12 * progress
        )
    
        inner_size = 4
    
        colour = scale_colour(
            MUZZLE_FLASH_COLOUR,
            0.55 + 0.45 * progress
        )
    
        self.canvas.create_line(
            centre_x - outer_size,
            centre_y,
            centre_x - inner_size,
            centre_y,
            fill=colour,
            width=2
        )
    
        self.canvas.create_line(
            centre_x + inner_size,
            centre_y,
            centre_x + outer_size,
            centre_y,
            fill=colour,
            width=2
        )
    
        self.canvas.create_line(
            centre_x,
            centre_y - outer_size,
            centre_x,
            centre_y - inner_size,
            fill=colour,
            width=2
        )
    
        self.canvas.create_line(
            centre_x,
            centre_y + inner_size,
            centre_x,
            centre_y + outer_size,
            fill=colour,
            width=2
        )
    
        diagonal_size = outer_size * 0.7
    
        self.canvas.create_line(
            centre_x - diagonal_size,
            centre_y - diagonal_size,
            centre_x - inner_size,
            centre_y - inner_size,
            fill=colour,
            width=1
        )
    
        self.canvas.create_line(
            centre_x + inner_size,
            centre_y + inner_size,
            centre_x + diagonal_size,
            centre_y + diagonal_size,
            fill=colour,
            width=1
        )
    
        self.canvas.create_line(
            centre_x + diagonal_size,
            centre_y - diagonal_size,
            centre_x + inner_size,
            centre_y - inner_size,
            fill=colour,
            width=1
        )
    
        self.canvas.create_line(
            centre_x - inner_size,
            centre_y + inner_size,
            centre_x - diagonal_size,
            centre_y + diagonal_size,
            fill=colour,
            width=1
        )



    def draw_heading_indicator(self):

        width = 220
        left = (
            SCREEN_WIDTH / 2 -
            width / 2
        )

        right = (
            SCREEN_WIDTH / 2 +
            width / 2
        )

        top = 24
        bottom = 52

        self.canvas.create_rectangle(
            left,
            top,
            right,
            bottom,
            outline=DIM_VECTOR_COLOUR,
            width=1
        )

        centre_x = SCREEN_WIDTH / 2

        self.canvas.create_line(
            centre_x,
            top,
            centre_x,
            bottom,
            fill=VECTOR_COLOUR,
            width=2
        )

        heading_text = (
            f"HEADING "
            f"{self.player.heading:06.1f}"
        )

        self.canvas.create_text(
            centre_x,
            bottom + 15,
            text=heading_text,
            anchor="center",
            fill=TEXT_COLOUR,
            font=(
                "Courier New",
                10,
                "bold"
            )
        )

    def draw_information(self):
        patrol_count = len(
            self.enemy_manager.enemies_in_state(
                ENEMY_STATE_PATROL
            )
        )

        chase_count = len(
            self.enemy_manager.enemies_in_state(
                ENEMY_STATE_CHASE
            )
        )

        aim_count = len(
            self.enemy_manager.enemies_in_state(
                ENEMY_STATE_AIM
            )
        )

        search_count = len(
            self.enemy_manager.enemies_in_state(
                ENEMY_STATE_SEARCH
            )
        )

        avoid_count = len(
            self.enemy_manager.avoiding_enemies()
        )

        blocked_count = len(
            self.enemy_manager.blocked_enemies()
        )

        information = (
            "BATTLEZONE VECTOR ENGINE - STAGE 12\n"
            "\n"
            "W/UP: FORWARD\n"
            "S/DOWN: REVERSE\n"
            "A/LEFT: TURN LEFT\n"
            "D/RIGHT: TURN RIGHT\n"
            "SPACE: FIRE\n"
            "TAB: RADAR ON/OFF\n"
            "PGUP/PGDN: RADAR RANGE\n"
            "R: RESET   ESC: QUIT\n"
            "\n"
            f"POSITION X: "
            f"{self.player.position.x:8.2f}\n"
            f"POSITION Z: "
            f"{self.player.position.z:8.2f}\n"
            f"HEADING:    "
            f"{self.player.heading:8.2f}\n"
            f"LINES:      "
            f"{self.lines_drawn:8d}\n"
            f"PLAYER SHOTS:"
            f"{len(self.weapon.active_projectiles()):7d}\n"
            f"ENEMY SHOTS:"
            f"{len(self.enemy_manager.active_projectiles()):8d}\n"
            f"PATROL:     "
            f"{patrol_count:8d}\n"
            f"CHASE:      "
            f"{chase_count:8d}\n"
            f"AIM:        "
            f"{aim_count:8d}\n"
            f"SEARCH:     "
            f"{search_count:8d}\n"
            f"FPS:        "
            f"{self.frames_per_second:8.1f}\n"
            f"AVOID:      "
            f"{avoid_count:8d}\n"
            f"BLOCKED:    "
            f"{blocked_count:8d}\n"
        )

        self.canvas.create_text(
            16,
            16,
            text=information,
            anchor="nw",
            fill=TEXT_COLOUR,
            font=(
                "Courier New",
                11,
                "bold"
            )
        )

    def render(self):
        self.canvas.delete("all")

        self.draw_horizon()

        self.lines_drawn = 0
        self.renderer.models_culled = 0

        for model in self.world.models:
            self.lines_drawn += (
                self.renderer.render_model(
                    model
                )
            )

        for enemy_model in (
                self.enemy_manager.enemy_models()
        ):
            self.lines_drawn += (
                self.renderer.render_model(
                    enemy_model
                )
            )

        for projectile_model in (
                self.weapon.projectile_models()
        ):
            self.lines_drawn += (
                self.renderer.render_model(
                    projectile_model
                )
            )

        for projectile_model in (
                self.enemy_manager.projectile_models()
        ):
            self.lines_drawn += (
                self.renderer.render_model(
                    projectile_model
                )
            )

        for explosion_model in (
                self.combat_manager.explosion_models()
        ):
            self.lines_drawn += (
                self.renderer.render_model(
                    explosion_model
                )
            )
            
            
        for impact_model in (
                self.combat_manager.impact_models()
        ):
            self.lines_drawn += (
                self.renderer.render_model(
                    impact_model
                )
            )            

        self.models_culled = (
            self.renderer.models_culled
        )

        self.draw_crosshair()
        self.draw_muzzle_flash()
        self.draw_heading_indicator()
        self.draw_information()
        self.draw_weapon_status()
        self.draw_focus_indicator()
        self.draw_enemy_warning()
        self.draw_combat_status()
        self.draw_player_hit_flash()
        self.draw_radar()
        self.draw_target_information()
        self.draw_player_destroyed()
        self.draw_game_state_overlay()


    def draw_combat_status(self):
        """
        Draw the player's combat status in the lower-right corner.
        """
        panel_right = (
            SCREEN_WIDTH -
            16
        )

        panel_bottom = (
            SCREEN_HEIGHT -
            16
        )

        # Create one # for each remaining armour point.
        health_display = (
            "#" *
            self.player_combat.health
        )

        # Create one - for each missing armour point.
        missing_health = (
            "-" *
            (
                self.player_combat.maximum_health -
                self.player_combat.health
            )
        )

        status = (
            "COMBAT\n"
            f"ARMOUR: "
            f"[{health_display}{missing_health}]\n"
            f"LIVES:  "
            f"{self.game_session.lives:6d}\n"
            f"WAVE:   "
            f"{self.game_session.wave_number:6d}\n"
            f"SCORE:  "
            f"{self.player_combat.score:06d}\n"
            f"HOSTILE SHOTS: "
            f"{len(self.enemy_manager.active_projectiles()):3d}"
        )

        if not self.player_combat.is_alive():
            colour = "#ff4444"

        elif self.player_combat.health <= 1:
            colour = "#ff8844"

        else:
            colour = TEXT_COLOUR

        self.canvas.create_text(
            panel_right,
            panel_bottom,
            text=status,
            anchor="se",
            justify="right",
            fill=colour,
            font=(
                "Courier New",
                11,
                "bold"
            )
        )


    def draw_game_state_overlay(self):
        state = self.game_session.state

        if state == GAME_STATE_PLAYING:
            return

        centre_x = SCREEN_WIDTH / 2
        centre_y = SCREEN_HEIGHT / 2

        if state == GAME_STATE_PAUSED:
            title = "PAUSED"
            subtitle = "PRESS P TO CONTINUE"
            colour = "#ffff55"

        elif state == GAME_STATE_PLAYER_DESTROYED:
            title = "TANK DESTROYED"
            subtitle = (
                f"RESPAWNING IN "
                f"{self.game_session.state_timer:.1f}"
            )
            colour = "#ff4444"

        elif state == GAME_STATE_WAVE_COMPLETE:
            title = (
                f"WAVE "
                f"{self.game_session.wave_number} "
                f"COMPLETE"
            )

            subtitle = (
                f"NEXT WAVE IN "
                f"{self.game_session.state_timer:.1f}"
            )

            colour = "#00ff55"

        elif state == GAME_STATE_GAME_OVER:
            title = "GAME OVER"
            subtitle = "PRESS R TO RESTART"
            colour = "#ff4444"

        else:
            return

        panel_width = 560
        panel_height = 140

        self.canvas.create_rectangle(
            centre_x - panel_width / 2,
            centre_y - panel_height / 2,
            centre_x + panel_width / 2,
            centre_y + panel_height / 2,
            fill="#110000",
            outline=colour,
            width=4
        )

        self.canvas.create_text(
            centre_x,
            centre_y - 22,
            text=title,
            fill=colour,
            font=(
                "Courier New",
                28,
                "bold"
            )
        )

        self.canvas.create_text(
            centre_x,
            centre_y + 28,
            text=subtitle,
            fill="#ffffff",
            font=(
                "Courier New",
                14,
                "bold"
            )
        )

    def draw_player_hit_flash(self):
        if not self.player_combat.hit_flash_active():
            return

        brightness = (
            self.player_combat.hit_flash_remaining /
            PLAYER_HIT_FLASH_DURATION
        )

        colour = scale_colour(
            "#ff0000",
            clamp(
                brightness,
                0.2,
                1.0
            )
        )

        inset = 5

        self.canvas.create_rectangle(
            inset,
            inset,
            SCREEN_WIDTH - inset,
            SCREEN_HEIGHT - inset,
            outline=colour,
            width=8
        )

        self.canvas.create_text(
            SCREEN_WIDTH / 2,
            SCREEN_HEIGHT / 2 + 75,
            text="ARMOUR HIT",
            fill=colour,
            font=(
                "Courier New",
                20,
                "bold"
            )
        )


    def calculate_delta_time(self):

        current_time = time.perf_counter()

        delta_time = (
            current_time -
            self.last_frame_time
        )

        self.last_frame_time = (
            current_time
        )

        delta_time = min(
            delta_time,
            MAX_DELTA_TIME
        )

        if delta_time > EPSILON:

            self.frames_per_second = (
                1.0 / delta_time
            )

        return delta_time

    def update_frame(self):
        if not self.running:
            return

        delta_time = (
            self.calculate_delta_time()
        )

        if self.game_session.is_paused():
            self.render()

            self.root.after(
                TARGET_FRAME_TIME_MS,
                self.update_frame
            )

            return

        if self.game_session.is_playing():
            if self.player_combat.is_alive():
                self.process_input(
                    delta_time
                )

            self.weapon.update(
                delta_time
            )

            self.player_combat.update(
                delta_time
            )

            self.enemy_manager.update(
                delta_time,
                self.player.position,
                self.world.solid_models()
            )

            self.combat_manager.update(
                delta_time
            )

        self.update_game_state(
            delta_time
        )

        self.update_camera()
        self.render()

        if self.running:
            self.root.after(
                TARGET_FRAME_TIME_MS,
                self.update_frame
            )

    def close(self, event=None):
        """
        Stop the game loop and close the window safely.
        """
        if not self.running:
            return

        self.running = False
        self.keys_down.clear()

        try:
            self.root.destroy()
        except tk.TclError:
            pass


    def draw_weapon_status(self):
        """
        Draw a compact weapon-status panel.
        """
        panel_right = (
            SCREEN_WIDTH - 16
        )
    
        panel_top = 16
    
        if self.weapon.can_fire():
            weapon_state = "READY"
            state_colour = VECTOR_COLOUR
        else:
            weapon_state = "RELOAD"
            state_colour = PROJECTILE_COLOUR
    
        weapon_text = (
            "WEAPON\n"
            f"{weapon_state}\n"
            "\n"
            f"ACTIVE: "
            f"{len(self.weapon.active_projectiles()):3d}\n"
            f"FIRED:  "
            f"{self.weapon.shots_fired:3d}"
        )
    
        self.canvas.create_text(
            panel_right,
            panel_top,
            text=weapon_text,
            anchor="ne",
            justify="right",
            fill=state_colour,
            font=(
                "Courier New",
                11,
                "bold"
            )
        )


    def focus_received(self, event=None):
        """
        Record that the game window has received focus.

        FocusIn can also be generated by child widgets, so verify
        that the application currently owns a focused widget.
        """
        try:
            self.has_keyboard_focus = (
                self.root.focus_get() is not None
            )
        except tk.TclError:
            self.has_keyboard_focus = False

    def focus_lost(self, event=None):
        """
        Record that another window has received keyboard focus.

        Clear held keys because Tkinter may not receive KeyRelease
        events after focus moves back to Spyder or another window.
        """
        self.has_keyboard_focus = False
        self.keys_down.clear()

    def canvas_clicked(self, event=None):
        """
        Give keyboard focus to the canvas when it is clicked.
        """
        try:
            self.canvas.focus_set()

            self.has_keyboard_focus = (
                self.root.focus_get() is not None
            )

        except tk.TclError:
            self.has_keyboard_focus = False

    def draw_focus_indicator(self):
        """
        Show whether the game is receiving keyboard input.
        """
        centre_x = SCREEN_WIDTH / 2

        if self.has_keyboard_focus:
            message = "FOCUS: ACTIVE"

            text_colour = VECTOR_COLOUR
            background_colour = "#002200"
            outline_colour = VECTOR_COLOUR

            panel_width = 150

        else:
            message = "CLICK GAME WINDOW TO ENABLE CONTROLS"

            text_colour = PROJECTILE_COLOUR
            background_colour = "#332200"
            outline_colour = PROJECTILE_COLOUR

            panel_width = 330

        # Draw below the heading panel so the two displays do not
        # cover one another.
        panel_top = 78
        panel_bottom = 106

        panel_left = (
            centre_x -
            panel_width / 2
        )

        panel_right = (
            centre_x +
            panel_width / 2
        )

        self.canvas.create_rectangle(
            panel_left,
            panel_top,
            panel_right,
            panel_bottom,
            fill=background_colour,
            outline=outline_colour,
            width=2
        )

        self.canvas.create_text(
            centre_x,
            (
                panel_top +
                panel_bottom
            ) / 2,
            text=message,
            fill=text_colour,
            font=(
                "Courier New",
                11,
                "bold"
            )
        )

    def request_game_focus(self):
        """
        Request keyboard focus after the window has appeared.

        Windows or Spyder may prevent a new window from taking focus,
        so clicking the canvas remains the reliable fallback.
        """
        if not self.running:
            return

        try:
            self.root.lift()
            self.canvas.focus_set()

            self.has_keyboard_focus = (
                self.root.focus_get() is not None
            )

        except tk.TclError:
            self.has_keyboard_focus = False

    def draw_enemy_warning(self):
        """
        Display an alert when one or more enemies are tracking
        the player.
        """
        alerted_count = len(
            self.enemy_manager.alerted_enemies()
        )

        aiming_count = len(
            self.enemy_manager.aiming_enemies()
        )

        if alerted_count == 0:
            return

        centre_x = SCREEN_WIDTH / 2

        panel_top = 116
        panel_bottom = 148

        if aiming_count > 0:
            message = (
                f"WARNING: "
                f"{aiming_count} ENEMY "
                f"{'IS' if aiming_count == 1 else 'ARE'} "
                f"AIMING"
            )

            text_colour = "#ffff00"
            background_colour = "#332200"
            outline_colour = "#ffff00"

        else:
            message = (
                f"WARNING: DETECTED BY "
                f"{alerted_count} "
                f"{'ENEMY' if alerted_count == 1 else 'ENEMIES'}"
            )

            text_colour = "#ff8800"
            background_colour = "#331600"
            outline_colour = "#ff8800"

        self.canvas.create_rectangle(
            centre_x - 190,
            panel_top,
            centre_x + 190,
            panel_bottom,
            fill=background_colour,
            outline=outline_colour,
            width=2
        )

        self.canvas.create_text(
            centre_x,
            (
                panel_top +
                panel_bottom
            ) / 2,
            text=message,
            fill=text_colour,
            font=(
                "Courier New",
                12,
                "bold"
            )
        )
        
    def draw_player_destroyed(self):
        """
        Display a clear game-over message when armour reaches zero.
        """
        if self.player_combat.is_alive():
            return

        centre_x = SCREEN_WIDTH / 2
        centre_y = SCREEN_HEIGHT / 2

        panel_width = 540
        panel_height = 130

        self.canvas.create_rectangle(
            centre_x - panel_width / 2,
            centre_y - panel_height / 2,
            centre_x + panel_width / 2,
            centre_y + panel_height / 2,
            fill="#220000",
            outline="#ff4444",
            width=4
        )

        self.canvas.create_text(
            centre_x,
            centre_y - 22,
            text="TANK DESTROYED",
            fill="#ff4444",
            font=(
                "Courier New",
                28,
                "bold"
            )
        )

        self.canvas.create_text(
            centre_x,
            centre_y + 25,
            text="PRESS R TO RESTART",
            fill="#ffff55",
            font=(
                "Courier New",
                16,
                "bold"
            )
        )        
        
    def targeted_enemy(self):
        """
        Return the closest active enemy inside the player's targeting
        cone, or None when the reticle is not aligned with an enemy.

        This is an angular targeting test. Projectile collision remains
        the authority for whether a shot actually hits.
        """
        closest_enemy = None
        closest_distance = None

        for enemy in (
                self.enemy_manager.active_enemies()
        ):
            enemy_distance = horizontal_distance(
                self.player.position,
                enemy.position
            )

            if (
                enemy_distance >
                PLAYER_TARGETING_MAX_DISTANCE
            ):
                continue

            enemy_heading = heading_to_position(
                self.player.position,
                enemy.position
            )

            heading_error = (
                absolute_heading_difference(
                    self.player.heading,
                    enemy_heading
                )
            )

            # Let nearby tanks occupy a slightly larger angular target.
            physical_allowance = math.degrees(
                math.atan2(
                    ENEMY_COLLISION_RADIUS,
                    max(
                        enemy_distance,
                        EPSILON
                    )
                )
            )

            allowed_error = max(
                PLAYER_TARGETING_ANGLE,
                physical_allowance
            )

            if heading_error > allowed_error:
                continue
            
            if not self.enemy_has_clear_shot(
                    enemy
            ):
                continue            
            

            if (
                closest_enemy is None
                or
                enemy_distance <
                closest_distance
            ):
                closest_enemy = enemy
                closest_distance = enemy_distance

        return closest_enemy   

    def radar_centre(self):
        """
        Return the centre of the lower-left radar panel.
        """
        centre_x = (
            RADAR_MARGIN +
            RADAR_PANEL_SIZE / 2
        )

        centre_y = (
            SCREEN_HEIGHT -
            RADAR_MARGIN -
            RADAR_PANEL_SIZE / 2
        )

        return (
            centre_x,
            centre_y
        )
 
    
    def draw_radar_background(
            self,
            centre_x,
            centre_y,
            incoming_threat=False
    ):
        """
        Draw the radar panel, range rings, axes, and player marker.
        """
        panel_half = (
            RADAR_PANEL_SIZE / 2
        )

        if incoming_threat:
            outline_colour = (
                RADAR_THREAT_COLOUR
            )

            outline_width = 4
        else:
            outline_colour = (
                RADAR_GRID_COLOUR
            )

            outline_width = 2

        self.canvas.create_rectangle(
            centre_x - panel_half,
            centre_y - panel_half,
            centre_x + panel_half,
            centre_y + panel_half,
            fill=RADAR_BACKGROUND_COLOUR,
            outline=outline_colour,
            width=outline_width
        )

        # Outer and half-range rings.
        self.canvas.create_oval(
            centre_x - RADAR_RADIUS,
            centre_y - RADAR_RADIUS,
            centre_x + RADAR_RADIUS,
            centre_y + RADAR_RADIUS,
            outline=RADAR_GRID_COLOUR,
            width=2
        )

        half_radius = (
            RADAR_RADIUS / 2.0
        )

        self.canvas.create_oval(
            centre_x - half_radius,
            centre_y - half_radius,
            centre_x + half_radius,
            centre_y + half_radius,
            outline=RADAR_GRID_COLOUR,
            width=1
        )

        # Radar axes.
        self.canvas.create_line(
            centre_x - RADAR_RADIUS,
            centre_y,
            centre_x + RADAR_RADIUS,
            centre_y,
            fill=RADAR_GRID_COLOUR,
            width=1
        )

        self.canvas.create_line(
            centre_x,
            centre_y - RADAR_RADIUS,
            centre_x,
            centre_y + RADAR_RADIUS,
            fill=RADAR_GRID_COLOUR,
            width=1
        )

        # Player marker points upward.
        self.canvas.create_polygon(
            centre_x,
            centre_y - 8,
            centre_x - 6,
            centre_y + 6,
            centre_x,
            centre_y + 3,
            centre_x + 6,
            centre_y + 6,
            outline=RADAR_PLAYER_COLOUR,
            fill="",
            width=2
        )

        self.canvas.create_text(
            centre_x,
            centre_y - panel_half + 12,
            text=(
                f"RADAR "
                f"{self.radar.current_range():.0f}"
            ),
            fill=RADAR_PLAYER_COLOUR,
            font=(
                "Courier New",
                9,
                "bold"
            )
        )    
    



    def draw_enemy_radar_blip(
            self,
            centre_x,
            centre_y,
            contact
    ):
        """
        Draw one enemy contact on the tactical radar.

        Radar symbols:
        - AIM: yellow diamond
        - CHASE: orange triangle
        - AVOID: cyan X
        - SEARCH: magenta hollow square
        - PATROL: red square
        """
        enemy = contact["enemy"]

        radar_x = contact["radar_x"]
        radar_y = contact["radar_y"]

        inside_range = contact[
            "inside_range"
        ]

        covered = contact[
            "covered"
        ]

        colour = contact[
            "colour"
        ]

        maximum_radius = (
            RADAR_RADIUS -
            RADAR_EDGE_PADDING
        )

        if not inside_range:
            radar_x, radar_y = (
                clamp_radar_coordinates(
                    radar_x,
                    radar_y,
                    maximum_radius
                )
            )

        screen_x = (
            centre_x +
            radar_x
        )

        screen_y = (
            centre_y +
            radar_y
        )

        size = RADAR_BLIP_SIZE

        if enemy.state == ENEMY_STATE_AIM:
            # Diamond.
            self.canvas.create_polygon(
                screen_x,
                screen_y - size - 2,
                screen_x + size + 2,
                screen_y,
                screen_x,
                screen_y + size + 2,
                screen_x - size - 2,
                screen_y,
                outline=colour,
                fill=(
                    colour
                    if not covered
                    else ""
                ),
                width=2
            )

        elif enemy.state == ENEMY_STATE_CHASE:
            # Triangle.
            self.canvas.create_polygon(
                screen_x,
                screen_y - size - 1,
                screen_x - size,
                screen_y + size,
                screen_x + size,
                screen_y + size,
                outline=colour,
                fill=(
                    colour
                    if not covered
                    else ""
                ),
                width=2
            )

        elif enemy.state == ENEMY_STATE_AVOID:
            # Cyan X indicates active obstacle avoidance.
            self.canvas.create_line(
                screen_x - size,
                screen_y - size,
                screen_x + size,
                screen_y + size,
                fill=colour,
                width=2
            )

            self.canvas.create_line(
                screen_x + size,
                screen_y - size,
                screen_x - size,
                screen_y + size,
                fill=colour,
                width=2
            )

        elif enemy.state == ENEMY_STATE_SEARCH:
            # Hollow square.
            self.canvas.create_rectangle(
                screen_x - size,
                screen_y - size,
                screen_x + size,
                screen_y + size,
                outline=colour,
                width=2
            )

        else:
            # Patrol square.
            self.canvas.create_rectangle(
                screen_x - size,
                screen_y - size,
                screen_x + size,
                screen_y + size,
                outline=colour,
                fill=(
                    colour
                    if not covered
                    else ""
                ),
                width=2
            )

        if not inside_range:
            # Centre point identifies an edge-clamped contact.
            self.canvas.create_oval(
                screen_x - 1,
                screen_y - 1,
                screen_x + 1,
                screen_y + 1,
                fill=colour,
                outline=colour
            )


    def draw_projectile_radar_blip(
            self,
            centre_x,
            centre_y,
            contact
    ):
        """
        Draw one hostile projectile contact on the radar.

        Ordinary hostile projectiles appear red.
        Incoming projectile threats appear larger and yellow.
        """
        radar_x = contact["radar_x"]
        radar_y = contact["radar_y"]

        inside_range = contact[
            "inside_range"
        ]

        threatening = contact[
            "threatening"
        ]

        maximum_radius = (
            RADAR_RADIUS -
            RADAR_EDGE_PADDING
        )

        if not inside_range:
            radar_x, radar_y = (
                clamp_radar_coordinates(
                    radar_x,
                    radar_y,
                    maximum_radius
                )
            )

        screen_x = (
            centre_x +
            radar_x
        )

        screen_y = (
            centre_y +
            radar_y
        )

        if threatening:
            colour = RADAR_THREAT_COLOUR

            size = (
                RADAR_PROJECTILE_SIZE +
                2
            )
        else:
            colour = RADAR_PROJECTILE_COLOUR
            size = RADAR_PROJECTILE_SIZE

        self.canvas.create_oval(
            screen_x - size,
            screen_y - size,
            screen_x + size,
            screen_y + size,
            fill=colour,
            outline=colour
        )

        if threatening:
            ring_size = (
                size +
                3
            )

            self.canvas.create_oval(
                screen_x - ring_size,
                screen_y - ring_size,
                screen_x + ring_size,
                screen_y + ring_size,
                outline=colour,
                width=1
            )

    def draw_radar(self):
        """
        Draw the complete rotating tactical radar.
        """
        if not self.radar.visible:
            return

        centre_x, centre_y = (
            self.radar_centre()
        )

        incoming = (
            self.radar.incoming_projectiles(
                self.player,
                self.enemy_manager
            )
        )

        self.draw_radar_background(
            centre_x,
            centre_y,
            incoming_threat=(
                len(incoming) > 0
            )
        )

        enemy_contacts = (
            self.radar.enemy_contacts(
                self.player,
                self.enemy_manager,
                self.world
            )
        )

        for contact in enemy_contacts:
            self.draw_enemy_radar_blip(
                centre_x,
                centre_y,
                contact
            )

        projectile_contacts = (
            self.radar.projectile_contacts(
                self.player,
                self.enemy_manager
            )
        )

        for contact in projectile_contacts:
            self.draw_projectile_radar_blip(
                centre_x,
                centre_y,
                contact
            )

        if incoming:
            self.canvas.create_text(
                centre_x,
                centre_y +
                RADAR_PANEL_SIZE / 2 -
                12,
                text=(
                    f"INCOMING: "
                    f"{len(incoming)}"
                ),
                fill=RADAR_THREAT_COLOUR,
                font=(
                    "Courier New",
                    9,
                    "bold"
                )
            )


    def aligned_enemy(self):
        """
        Return the closest enemy inside the player's targeting cone,
        regardless of whether scenery blocks the shot.
        """
        closest_enemy = None
        closest_distance = None

        for enemy in (
                self.enemy_manager.active_enemies()
        ):
            enemy_distance = (
                horizontal_distance(
                    self.player.position,
                    enemy.position
                )
            )

            if (
                enemy_distance >
                PLAYER_TARGETING_MAX_DISTANCE
            ):
                continue

            enemy_heading = heading_to_position(
                self.player.position,
                enemy.position
            )

            heading_error = (
                absolute_heading_difference(
                    self.player.heading,
                    enemy_heading
                )
            )

            physical_allowance = math.degrees(
                math.atan2(
                    ENEMY_COLLISION_RADIUS,
                    max(
                        enemy_distance,
                        EPSILON
                    )
                )
            )

            allowed_error = max(
                PLAYER_TARGETING_ANGLE,
                physical_allowance
            )

            if heading_error > allowed_error:
                continue

            if (
                closest_enemy is None
                or
                enemy_distance <
                closest_distance
            ):
                closest_enemy = enemy
                closest_distance = enemy_distance

        return closest_enemy

    def draw_target_information(self):
        """
        Show information about the closest aligned enemy.
        """
        enemy = self.aligned_enemy()

        if enemy is None:
            return

        clear_shot = (
            self.enemy_has_clear_shot(
                enemy
            )
        )

        distance = horizontal_distance(
            self.player.position,
            enemy.position
        )

        health_marks = (
            "#" *
            enemy.health
        )

        missing_marks = (
            "-" *
            (
                enemy.maximum_health -
                enemy.health
            )
        )

        cover_text = (
            "CLEAR"
            if clear_shot
            else "BLOCKED"
        )

        colour = (
            TARGET_LOCK_COLOUR
            if clear_shot
            else RADAR_COVERED_COLOUR
        )

        information = (
            f"TARGET {distance:05.1f}\n"
            f"STATE:  {enemy.state}\n"
            f"ARMOUR: "
            f"[{health_marks}{missing_marks}]\n"
            f"COVER:  {cover_text}"
        )

        self.canvas.create_text(
            SCREEN_WIDTH / 2 + 70,
            SCREEN_HEIGHT / 2 + 52,
            text=information,
            anchor="nw",
            fill=colour,
            font=(
                "Courier New",
                10,
                "bold"
            )
        )




    
        
# ============================================================
# TEST HELPERS
# ============================================================

def approximately_equal(
        a,
        b,
        tolerance=1e-6
):

    return abs(a - b) <= tolerance


def vectors_approximately_equal(
        a,
        b,
        tolerance=1e-6
):

    return (
        approximately_equal(
            a.x,
            b.x,
            tolerance
        )
        and
        approximately_equal(
            a.y,
            b.y,
            tolerance
        )
        and
        approximately_equal(
            a.z,
            b.z,
            tolerance
        )
    )


def print_test_result(name, passed):

    prefix = (
        "PASS"
        if passed
        else "FAIL"
    )

    print(f"{prefix}: {name}")

    return passed


# ============================================================
# STAGE 3 TESTS
# ============================================================

def test_stage2_core():

    cube = create_cube_model(
        position=Vector3(
            0,
            0,
            10
        )
    )

    pyramid = create_pyramid_model()

    model_test = (
        cube.validate()
        and
        pyramid.validate()
        and
        len(cube.vertices) == 8
        and
        len(cube.edges) == 12
        and
        len(pyramid.vertices) == 5
        and
        len(pyramid.edges) == 8
    )

    camera = Camera()

    projected = project_point(
        Vector3(0, 0, 10),
        camera
    )

    projection_test = (
        approximately_equal(
            projected[0],
            SCREEN_WIDTH / 2
        )
        and
        approximately_equal(
            projected[1],
            SCREEN_HEIGHT / 2
        )
    )

    clipping_test = (
        clip_line_to_near_plane(
            Vector3(0, 0, -1),
            Vector3(0, 0, 5),
            camera.near_plane
        )
        is not None
    )

    return (
        model_test
        and
        projection_test
        and
        clipping_test
    )


def test_player_defaults():

    player = PlayerTank()

    return (
        vectors_approximately_equal(
            player.position,
            Vector3()
        )
        and
        approximately_equal(
            player.heading,
            0.0
        )
    )


def test_forward_vector_heading_zero():

    player = PlayerTank(
        heading=0.0
    )

    expected = Vector3(
        0.0,
        0.0,
        1.0
    )

    return vectors_approximately_equal(
        player.forward_vector(),
        expected
    )


def test_forward_vector_heading_90():

    player = PlayerTank(
        heading=90.0
    )

    expected = Vector3(
        1.0,
        0.0,
        0.0
    )

    return vectors_approximately_equal(
        player.forward_vector(),
        expected
    )


def test_forward_vector_heading_180():

    player = PlayerTank(
        heading=180.0
    )

    expected = Vector3(
        0.0,
        0.0,
        -1.0
    )

    return vectors_approximately_equal(
        player.forward_vector(),
        expected
    )


def test_forward_vector_is_normalized():

    player = PlayerTank(
        heading=37.0
    )

    return approximately_equal(
        player.forward_vector().magnitude(),
        1.0
    )


def test_move_forward():

    player = PlayerTank(
        move_speed=10.0
    )

    player.move_forward(
        0.5
    )

    expected = Vector3(
        0.0,
        0.0,
        5.0
    )

    return vectors_approximately_equal(
        player.position,
        expected
    )


def test_move_forward_at_90():

    player = PlayerTank(
        heading=90.0,
        move_speed=10.0
    )

    player.move_forward(
        0.5
    )

    expected = Vector3(
        5.0,
        0.0,
        0.0
    )

    return vectors_approximately_equal(
        player.position,
        expected
    )


def test_move_backward():

    player = PlayerTank(
        reverse_speed=4.0
    )

    player.move_backward(
        0.5
    )

    expected = Vector3(
        0.0,
        0.0,
        -2.0
    )

    return vectors_approximately_equal(
        player.position,
        expected
    )


def test_turn_right():

    player = PlayerTank(
        turn_speed=90.0
    )

    player.turn_right(
        0.5
    )

    return approximately_equal(
        player.heading,
        45.0
    )


def test_turn_left_wraps():

    player = PlayerTank(
        heading=10.0,
        turn_speed=90.0
    )

    player.turn_left(
        0.5
    )

    return approximately_equal(
        player.heading,
        325.0
    )


def test_turn_right_wraps():

    player = PlayerTank(
        heading=350.0,
        turn_speed=90.0
    )

    player.turn_right(
        0.5
    )

    return approximately_equal(
        player.heading,
        35.0
    )


def test_delta_time_independence():

    first_player = PlayerTank(
        move_speed=10.0
    )

    second_player = PlayerTank(
        move_speed=10.0
    )

    first_player.move_forward(
        1.0
    )

    for _ in range(10):

        second_player.move_forward(
            0.1
        )

    return vectors_approximately_equal(
        first_player.position,
        second_player.position
    )


def test_player_reset():

    player = PlayerTank(
        position=Vector3(
            10,
            0,
            20
        ),
        heading=145
    )

    player.reset()

    return (
        vectors_approximately_equal(
            player.position,
            Vector3()
        )
        and
        approximately_equal(
            player.heading,
            0.0
        )
    )


def test_camera_matches_player():

    player = PlayerTank(
        position=Vector3(
            4,
            0,
            12
        ),
        heading=60
    )

    camera = Camera(
        position=Vector3(
            player.position.x,
            player.position.y +
            PLAYER_EYE_HEIGHT,
            player.position.z
        ),
        yaw=player.heading
    )

    expected_position = Vector3(
        4,
        PLAYER_EYE_HEIGHT,
        12
    )

    return (
        vectors_approximately_equal(
            camera.position,
            expected_position
        )
        and
        approximately_equal(
            camera.yaw,
            60
        )
    )


def test_camera_view_after_turn():

    camera = Camera(
        position=Vector3(),
        yaw=90
    )

    world_point = Vector3(
        10,
        0,
        0
    )

    camera_point = world_to_camera(
        world_point,
        camera
    )

    expected = Vector3(
        0,
        0,
        10
    )

    return vectors_approximately_equal(
        camera_point,
        expected
    )


def test_world_contains_models():

    world = BattlezoneWorld()

    return len(world.models) >= 10


def test_world_models_valid():

    world = BattlezoneWorld()

    return all(
        model.validate()
        for model in world.models
    )


def test_world_models_stationary():

    world = BattlezoneWorld()

    original_positions = [
        model.position.copy()
        for model in world.models
    ]

    player = PlayerTank()

    player.move_forward(
        1.0
    )

    current_positions = [
        model.position
        for model in world.models
    ]

    return all(
        vectors_approximately_equal(
            original,
            current
        )
        for original, current
        in zip(
            original_positions,
            current_positions
        )
    )

# ============================================================
# STAGE 6 TESTS
# ============================================================

def test_heading_to_position_forward():
    heading = heading_to_position(
        Vector3(),
        Vector3(
            0.0,
            0.0,
            10.0
        )
    )

    return approximately_equal(
        heading,
        0.0
    )


def test_heading_to_position_right():
    heading = heading_to_position(
        Vector3(),
        Vector3(
            10.0,
            0.0,
            0.0
        )
    )

    return approximately_equal(
        heading,
        90.0
    )


def test_shortest_angle_difference():
    return (
        approximately_equal(
            shortest_angle_difference(
                350.0,
                10.0
            ),
            20.0
        )
        and
        approximately_equal(
            shortest_angle_difference(
                10.0,
                350.0
            ),
            -20.0
        )
    )


def test_move_angle_towards():
    return (
        approximately_equal(
            move_angle_towards(
                0.0,
                90.0,
                10.0
            ),
            10.0
        )
        and
        approximately_equal(
            move_angle_towards(
                350.0,
                10.0,
                30.0
            ),
            10.0
        )
    )


def test_enemy_model_valid():
    model = create_enemy_tank_model()

    return (
        model.validate()
        and
        model.name == "Enemy Tank"
        and
        len(model.vertices) > 30
        and
        len(model.edges) > 40
    )


def test_enemy_defaults():
    enemy = EnemyTank(
        position=Vector3(
            0.0,
            0.0,
            20.0
        )
    )

    return (
        enemy.active
        and
        enemy.waypoint_index == 0
        and
        approximately_equal(
            enemy.move_speed,
            ENEMY_MOVE_SPEED
        )
        and
        approximately_equal(
            enemy.turn_speed,
            ENEMY_TURN_SPEED
        )
    )


def test_enemy_forward_vector():
    enemy = EnemyTank(
        position=Vector3(),
        heading=90.0
    )

    expected = Vector3(
        1.0,
        0.0,
        0.0
    )

    return vectors_approximately_equal(
        enemy.forward_vector(),
        expected
    )


def test_enemy_moves_forward():
    enemy = EnemyTank(
        position=Vector3(),
        heading=0.0,
        move_speed=4.0
    )

    enemy.move_forward(
        0.5
    )

    expected = Vector3(
        0.0,
        GROUND_Y,
        2.0
    )

    return vectors_approximately_equal(
        enemy.position,
        expected
    )


def test_enemy_turns_gradually():
    enemy = EnemyTank(
        position=Vector3(),
        heading=0.0,
        turn_speed=60.0
    )

    enemy.face_towards(
        Vector3(
            10.0,
            0.0,
            0.0
        ),
        0.5
    )

    return approximately_equal(
        enemy.heading,
        30.0
    )


def test_enemy_advances_waypoint():
    enemy = EnemyTank(
        position=Vector3(),
        patrol_points=[
            Vector3(),
            Vector3(
                0.0,
                0.0,
                10.0
            )
        ]
    )

    enemy.update(
        0.1
    )

    return enemy.waypoint_index == 1


def test_enemy_model_tracks_state():
    enemy = EnemyTank(
        position=Vector3(),
        heading=0.0,
        patrol_points=[
            Vector3(
                0.0,
                0.0,
                20.0
            )
        ]
    )

    enemy.update(
        0.5
    )

    return (
        vectors_approximately_equal(
            enemy.model.position,
            enemy.position
        )
        and
        approximately_equal(
            enemy.model.rotation.y,
            enemy.heading
        )
    )


def test_enemy_stops_near_player():
    enemy = EnemyTank(
        position=Vector3(
            0.0,
            0.0,
            5.0
        ),
        heading=0.0,
        patrol_points=[
            Vector3(
                0.0,
                0.0,
                30.0
            )
        ]
    )

    original_position = (
        enemy.position.copy()
    )

    enemy.update(
        1.0,
        player_position=Vector3()
    )

    return vectors_approximately_equal(
        enemy.position,
        original_position
    )


def test_enemy_manager_creates_enemies():
    manager = EnemyManager()

    return (
        len(manager.enemies) == 3
        and
        len(manager.active_enemies()) == 3
        and
        len(manager.enemy_models()) == 3
    )


def test_enemy_manager_models_valid():
    manager = EnemyManager()

    return all(
        enemy.model.validate()
        for enemy in manager.enemies
    )


def test_enemy_manager_reset():
    manager = EnemyManager()

    manager.enemies[0].active = False

    manager.reset()

    return (
        len(manager.enemies) == 3
        and
        all(
            enemy.active
            for enemy in manager.enemies
        )
    )



# ============================================================
# STAGE 7 TESTS
# ============================================================

def test_horizontal_distance():
    first = Vector3(
        0.0,
        100.0,
        0.0
    )

    second = Vector3(
        3.0,
        -100.0,
        4.0
    )

    return approximately_equal(
        horizontal_distance(
            first,
            second
        ),
        5.0
    )


def test_absolute_heading_difference():
    return (
        approximately_equal(
            absolute_heading_difference(
                350.0,
                10.0
            ),
            20.0
        )
        and
        approximately_equal(
            absolute_heading_difference(
                10.0,
                350.0
            ),
            20.0
        )
    )


def test_position_inside_field_of_view():
    return position_within_field_of_view(
        observer_position=Vector3(),
        observer_heading=0.0,
        target_position=Vector3(
            2.0,
            0.0,
            10.0
        ),
        field_of_view=60.0
    )


def test_position_outside_field_of_view():
    return not position_within_field_of_view(
        observer_position=Vector3(),
        observer_heading=0.0,
        target_position=Vector3(
            10.0,
            0.0,
            0.0
        ),
        field_of_view=60.0
    )


def test_enemy_starts_patrolling():
    enemy = EnemyTank(
        position=Vector3(
            0.0,
            0.0,
            20.0
        )
    )

    return (
        enemy.state ==
        ENEMY_STATE_PATROL
        and
        enemy.model.colour ==
        ENEMY_PATROL_COLOUR
    )


def test_enemy_detects_player():
    enemy = EnemyTank(
        position=Vector3(),
        heading=0.0,
        patrol_points=[
            Vector3(
                0.0,
                0.0,
                30.0
            )
        ]
    )

    enemy.update(
        0.1,
        Vector3(
            0.0,
            0.0,
            20.0
        )
    )

    return (
        enemy.state ==
        ENEMY_STATE_CHASE
    )


def test_enemy_does_not_detect_behind():
    enemy = EnemyTank(
        position=Vector3(),
        heading=0.0,
        patrol_points=[
            Vector3(
                0.0,
                0.0,
                30.0
            )
        ]
    )

    player_position = Vector3(
        0.0,
        0.0,
        -15.0
    )

    return (
        not enemy.can_detect_player(
            player_position
        )
    )


def test_enemy_chases_player():
    enemy = EnemyTank(
        position=Vector3(),
        heading=0.0,
        patrol_points=[]
    )

    enemy.set_state(
        ENEMY_STATE_CHASE
    )

    player_position = Vector3(
        0.0,
        0.0,
        30.0
    )

    original_position = (
        enemy.position.copy()
    )

    enemy.update(
        0.5,
        player_position
    )

    return (
        enemy.position.z >
        original_position.z
        and
        enemy.state ==
        ENEMY_STATE_CHASE
    )


def test_enemy_enters_aim_state():
    enemy = EnemyTank(
        position=Vector3(),
        heading=0.0
    )

    enemy.set_state(
        ENEMY_STATE_CHASE
    )

    enemy.update(
        0.1,
        Vector3(
            0.0,
            0.0,
            10.0
        )
    )

    return (
        enemy.state ==
        ENEMY_STATE_AIM
        and
        enemy.model.colour ==
        ENEMY_AIM_COLOUR
    )


def test_enemy_returns_to_chase():
    enemy = EnemyTank(
        position=Vector3(),
        heading=0.0
    )

    enemy.set_state(
        ENEMY_STATE_AIM
    )

    enemy.update(
        0.1,
        Vector3(
            0.0,
            0.0,
            ENEMY_ATTACK_RANGE + 5.0
        )
    )

    return (
        enemy.state ==
        ENEMY_STATE_CHASE
    )


def test_enemy_enters_search_state():
    enemy = EnemyTank(
        position=Vector3(),
        heading=0.0
    )

    enemy.set_state(
        ENEMY_STATE_CHASE
    )

    enemy.remember_player_position(
        Vector3(
            0.0,
            0.0,
            20.0
        )
    )

    enemy.update(
        0.1,
        Vector3(
            0.0,
            0.0,
            ENEMY_DISENGAGE_RANGE + 20.0
        )
    )

    return (
        enemy.state ==
        ENEMY_STATE_SEARCH
        and
        approximately_equal(
            enemy.search_time_remaining,
            ENEMY_SEARCH_DURATION
        )
    )


def test_enemy_search_expires():
    enemy = EnemyTank(
        position=Vector3(),
        heading=0.0
    )

    enemy.set_state(
        ENEMY_STATE_SEARCH
    )

    enemy.search_time_remaining = 0.1

    enemy.last_known_player_position = (
        Vector3(
            0.0,
            0.0,
            20.0
        )
    )

    enemy.update(
        0.2,
        Vector3(
            100.0,
            0.0,
            100.0
        )
    )

    return (
        enemy.state ==
        ENEMY_STATE_PATROL
        and
        enemy.last_known_player_position
        is None
    )


def test_enemy_remembers_player():
    enemy = EnemyTank(
        position=Vector3(),
        heading=0.0,
        patrol_points=[
            Vector3(
                0.0,
                0.0,
                30.0
            )
        ]
    )

    player_position = Vector3(
        0.0,
        5.0,
        20.0
    )

    enemy.update(
        0.1,
        player_position
    )

    expected = Vector3(
        0.0,
        GROUND_Y,
        20.0
    )

    return vectors_approximately_equal(
        enemy.last_known_player_position,
        expected
    )


def test_enemy_state_colours():
    enemy = EnemyTank(
        position=Vector3()
    )

    test_states = [
        (
            ENEMY_STATE_PATROL,
            ENEMY_PATROL_COLOUR
        ),
        (
            ENEMY_STATE_CHASE,
            ENEMY_CHASE_COLOUR
        ),
        (
            ENEMY_STATE_AIM,
            ENEMY_AIM_COLOUR
        ),
        (
            ENEMY_STATE_SEARCH,
            ENEMY_SEARCH_COLOUR
        ),
    ]

    for state, expected_colour in test_states:
        enemy.set_state(
            state
        )

        enemy.update_model()

        if (
            enemy.model.colour !=
            expected_colour
        ):
            return False

    return True


def test_enemy_manager_reports_alert():
    manager = EnemyManager()

    manager.enemies[0].set_state(
        ENEMY_STATE_CHASE
    )

    manager.enemies[1].set_state(
        ENEMY_STATE_AIM
    )

    return (
        manager.player_detected()
        and
        len(
            manager.alerted_enemies()
        ) == 2
        and
        len(
            manager.aiming_enemies()
        ) == 1
    )


def test_enemy_reset_returns_to_patrol():
    enemy = EnemyTank(
        position=Vector3(),
        heading=0.0
    )

    enemy.set_state(
        ENEMY_STATE_AIM
    )

    enemy.last_known_player_position = (
        Vector3(
            10.0,
            0.0,
            10.0
        )
    )

    enemy.search_time_remaining = 2.0

    enemy.reset(
        Vector3(
            5.0,
            0.0,
            5.0
        ),
        heading=45.0
    )

    return (
        enemy.state ==
        ENEMY_STATE_PATROL
        and
        enemy.last_known_player_position
        is None
        and
        approximately_equal(
            enemy.search_time_remaining,
            0.0
        )
        and
        enemy.model.colour ==
        ENEMY_PATROL_COLOUR
    )

# ============================================================
# STAGE 8 TESTS
# ============================================================

def test_projectile_ownership():
    player_shot = Projectile(
        position=Vector3(),
        direction=Vector3(
            0.0,
            0.0,
            1.0
        ),
        owner=PROJECTILE_OWNER_PLAYER
    )

    enemy_shot = Projectile(
        position=Vector3(),
        direction=Vector3(
            0.0,
            0.0,
            1.0
        ),
        owner=PROJECTILE_OWNER_ENEMY
    )

    return (
        player_shot.belongs_to_player()
        and
        not player_shot.belongs_to_enemy()
        and
        enemy_shot.belongs_to_enemy()
        and
        not enemy_shot.belongs_to_player()
    )


def test_positions_collide():
    return (
        positions_collide(
            Vector3(),
            1.0,
            Vector3(
                1.5,
                0.0,
                0.0
            ),
            1.0
        )
        and
        not positions_collide(
            Vector3(),
            1.0,
            Vector3(
                3.0,
                0.0,
                0.0
            ),
            1.0
        )
    )


def test_player_combat_defaults():
    combat = PlayerCombatState()

    return (
        combat.health ==
        PLAYER_MAX_HEALTH
        and
        combat.score == 0
        and
        combat.is_alive()
        and
        not combat.is_invulnerable()
    )


def test_player_takes_damage():
    combat = PlayerCombatState()

    applied = combat.take_damage(
        1
    )

    return (
        applied
        and
        combat.health ==
        PLAYER_MAX_HEALTH - 1
        and
        combat.is_invulnerable()
        and
        combat.hit_flash_active()
    )


def test_player_invulnerability():
    combat = PlayerCombatState()

    first = combat.take_damage(
        1
    )

    second = combat.take_damage(
        1
    )

    return (
        first
        and
        not second
        and
        combat.health ==
        PLAYER_MAX_HEALTH - 1
    )


def test_player_invulnerability_expires():
    combat = PlayerCombatState()

    combat.take_damage(
        1
    )

    combat.update(
        PLAYER_INVULNERABILITY_DURATION
    )

    return not combat.is_invulnerable()


def test_player_score():
    combat = PlayerCombatState()

    combat.add_score(
        125
    )

    return combat.score == 125


def test_enemy_takes_damage():
    enemy = EnemyTank(
        position=Vector3()
    )

    result = enemy.take_damage(
        1
    )

    return (
        result
        and
        enemy.health ==
        ENEMY_MAX_HEALTH - 1
        and
        enemy.active
    )


def test_enemy_destroyed():
    enemy = EnemyTank(
        position=Vector3()
    )

    enemy.take_damage(
        ENEMY_MAX_HEALTH
    )

    return (
        not enemy.active
        and
        enemy.health == 0
        and
        approximately_equal(
            enemy.respawn_time_remaining,
            ENEMY_RESPAWN_DELAY
        )
    )


def test_enemy_respawns():
    enemy = EnemyTank(
        position=Vector3(
            10.0,
            0.0,
            20.0
        ),
        heading=45.0
    )

    enemy.take_damage(
        ENEMY_MAX_HEALTH
    )

    enemy.update(
        ENEMY_RESPAWN_DELAY,
        Vector3()
    )

    return (
        enemy.active
        and
        enemy.health ==
        ENEMY_MAX_HEALTH
        and
        vectors_approximately_equal(
            enemy.position,
            Vector3(
                10.0,
                GROUND_Y,
                20.0
            )
        )
        and
        approximately_equal(
            enemy.heading,
            45.0
        )
    )


def test_enemy_creates_projectile():
    enemy = EnemyTank(
        position=Vector3(),
        heading=0.0
    )

    enemy.set_state(
        ENEMY_STATE_AIM
    )

    projectile = enemy.create_projectile(
        Vector3(
            0.0,
            0.0,
            10.0
        )
    )

    return (
        projectile is not None
        and
        projectile.belongs_to_enemy()
        and
        approximately_equal(
            projectile.speed,
            ENEMY_PROJECTILE_SPEED
        )
    )


def test_enemy_fire_cooldown():
    enemy = EnemyTank(
        position=Vector3(),
        heading=0.0
    )

    enemy.set_state(
        ENEMY_STATE_AIM
    )

    player_position = Vector3(
        0.0,
        0.0,
        10.0
    )

    first = enemy.create_projectile(
        player_position
    )

    second = enemy.create_projectile(
        player_position
    )

    return (
        first is not None
        and
        second is None
    )


def test_explosion_expands():
    explosion = Explosion(
        position=Vector3()
    )

    explosion.update(
        0.1
    )

    return (
        explosion.model.scale.x >
        EXPLOSION_INITIAL_SIZE
    )


def test_explosion_expires():
    explosion = Explosion(
        position=Vector3()
    )

    explosion.update(
        EXPLOSION_DURATION
    )

    return not explosion.active


def test_player_projectile_hits_enemy():
    player = PlayerTank()
    weapon = PlayerWeapon()
    player_combat = PlayerCombatState()
    enemies = EnemyManager()

    for enemy in enemies.enemies:
        enemy.active = False

    target = enemies.enemies[0]
    target.active = True
    target.health = ENEMY_MAX_HEALTH
    target.position = Vector3(
        0.0,
        0.0,
        10.0
    )
    target.update_model()

    projectile = Projectile(
        position=target.position,
        direction=Vector3(
            0.0,
            0.0,
            1.0
        )
    )

    weapon.projectiles.append(
        projectile
    )

    combat = CombatManager(
        player,
        weapon,
        player_combat,
        enemies
    )

    combat.resolve_player_projectiles()

    return (
        not projectile.active
        and
        target.health ==
        ENEMY_MAX_HEALTH - 1
        and
        player_combat.score ==
        ENEMY_HIT_SCORE
    )


def test_player_destroys_enemy():
    player = PlayerTank()
    weapon = PlayerWeapon()
    player_combat = PlayerCombatState()
    enemies = EnemyManager()

    for enemy in enemies.enemies:
        enemy.active = False

    target = enemies.enemies[0]
    target.active = True
    target.health = 1
    target.position = Vector3(
        0.0,
        0.0,
        10.0
    )
    target.update_model()

    weapon.projectiles.append(
        Projectile(
            position=target.position,
            direction=Vector3(
                0.0,
                0.0,
                1.0
            )
        )
    )

    combat = CombatManager(
        player,
        weapon,
        player_combat,
        enemies
    )

    combat.resolve_player_projectiles()

    return (
        not target.active
        and
        player_combat.score ==
        ENEMY_DESTROY_SCORE
        and
        len(combat.explosions) == 1
    )


def test_enemy_projectile_hits_player():
    player = PlayerTank()
    weapon = PlayerWeapon()
    player_combat = PlayerCombatState()
    enemies = EnemyManager()

    enemies.projectiles.append(
        Projectile(
            position=Vector3(
                player.position.x,
                PLAYER_EYE_HEIGHT,
                player.position.z
            ),
            direction=Vector3(
                0.0,
                0.0,
                1.0
            ),
            owner=PROJECTILE_OWNER_ENEMY,
            colour=ENEMY_PROJECTILE_COLOUR
        )
    )

    combat = CombatManager(
        player,
        weapon,
        player_combat,
        enemies
    )

    combat.resolve_enemy_projectiles()

    return (
        player_combat.health ==
        PLAYER_MAX_HEALTH - 1
        and
        not enemies.projectiles[0].active
        and
        len(combat.explosions) == 1
    )


def test_combat_reset():
    player = PlayerTank()
    weapon = PlayerWeapon()
    player_combat = PlayerCombatState()
    enemies = EnemyManager()

    combat = CombatManager(
        player,
        weapon,
        player_combat,
        enemies
    )

    combat.create_explosion(
        Vector3()
    )

    combat.reset()

    return len(combat.explosions) == 0

# ============================================================
# STAGE 9 TESTS
# ============================================================

def create_test_solid_model(
        position=None,
        radius=2.0,
        minimum_y=0.0,
        maximum_y=4.0
):
    if position is None:
        position = Vector3()

    model = WireframeModel(
        name="Test Solid",
        vertices=[
            Vector3()
        ],
        edges=[],
        position=position.copy()
    )

    model.is_solid = True
    model.collision_radius = radius
    model.collision_min_y = minimum_y
    model.collision_max_y = maximum_y

    return model


def test_segment_circle_collision():
    parameter = (
        segment_circle_intersection_parameter(
            Vector3(
                -5.0,
                0.0,
                0.0
            ),
            Vector3(
                5.0,
                0.0,
                0.0
            ),
            Vector3(),
            1.0
        )
    )

    return (
        parameter is not None
        and
        approximately_equal(
            parameter,
            0.4
        )
    )


def test_segment_circle_miss():
    parameter = (
        segment_circle_intersection_parameter(
            Vector3(
                -5.0,
                0.0,
                5.0
            ),
            Vector3(
                5.0,
                0.0,
                5.0
            ),
            Vector3(),
            1.0
        )
    )

    return parameter is None


def test_vertical_cylinder_height():
    collision = (
        segment_vertical_cylinder_intersection(
            Vector3(
                -5.0,
                10.0,
                0.0
            ),
            Vector3(
                5.0,
                10.0,
                0.0
            ),
            Vector3(),
            2.0,
            0.0,
            4.0
        )
    )

    return collision is None


def test_swept_projectile_position():
    projectile = Projectile(
        position=Vector3(),
        direction=Vector3(
            0.0,
            0.0,
            1.0
        ),
        speed=20.0
    )

    projectile.update(
        0.5
    )

    return (
        vectors_approximately_equal(
            projectile.previous_position,
            Vector3()
        )
        and
        vectors_approximately_equal(
            projectile.position,
            Vector3(
                0.0,
                0.0,
                10.0
            )
        )
    )


def test_nearest_scenery_collision():
    first = create_test_solid_model(
        position=Vector3(
            0.0,
            0.0,
            5.0
        )
    )

    second = create_test_solid_model(
        position=Vector3(
            0.0,
            0.0,
            10.0
        )
    )

    collision = nearest_scenery_collision(
        Vector3(
            0.0,
            1.0,
            0.0
        ),
        Vector3(
            0.0,
            1.0,
            15.0
        ),
        [
            second,
            first
        ]
    )

    return (
        collision is not None
        and
        collision[2] is first
    )


def test_scenery_blocks_line_of_sight():
    model = create_test_solid_model(
        position=Vector3(
            0.0,
            0.0,
            5.0
        )
    )

    return scenery_blocks_line_of_sight(
        Vector3(
            0.0,
            1.0,
            0.0
        ),
        Vector3(
            0.0,
            1.0,
            10.0
        ),
        [
            model
        ]
    )


def test_non_solid_does_not_block():
    model = create_test_solid_model(
        position=Vector3(
            0.0,
            0.0,
            5.0
        )
    )

    model.disable_collision()

    return not scenery_blocks_line_of_sight(
        Vector3(
            0.0,
            1.0,
            0.0
        ),
        Vector3(
            0.0,
            1.0,
            10.0
        ),
        [
            model
        ]
    )


def test_world_has_solid_scenery():
    world = BattlezoneWorld()

    return (
        len(
            world.solid_models()
        ) > 0
        and
        all(
            model.name in {
                "Cube",
                "Pyramid",
                "Rock",
            }
            for model in world.solid_models()
        )
    )


def test_grid_is_not_solid():
    world = BattlezoneWorld()

    grid = world.model_named(
        "Ground Grid"
    )

    return (
        grid is not None
        and
        not grid.is_solid
    )


def test_tank_blocked_by_scenery():
    model = create_test_solid_model(
        position=Vector3(
            0.0,
            0.0,
            5.0
        ),
        radius=2.0
    )

    return tank_position_blocked(
        Vector3(
            0.0,
            0.0,
            3.5
        ),
        1.0,
        [
            model
        ]
    )


def test_tank_clear_of_scenery():
    model = create_test_solid_model(
        position=Vector3(
            0.0,
            0.0,
            10.0
        ),
        radius=2.0
    )

    return not tank_position_blocked(
        Vector3(),
        1.0,
        [
            model
        ]
    )


def test_impact_expands():
    impact = ImpactEffect(
        position=Vector3()
    )

    impact.update(
        0.05
    )

    return (
        impact.model.scale.x >
        1.0
    )


def test_impact_expires():
    impact = ImpactEffect(
        position=Vector3()
    )

    impact.update(
        IMPACT_DURATION
    )

    return not impact.active


def test_player_projectile_hits_scenery_first():
    player = PlayerTank()
    weapon = PlayerWeapon()
    player_combat = PlayerCombatState()
    enemies = EnemyManager()
    world = BattlezoneWorld()

    blocker = create_test_solid_model(
        position=Vector3(
            0.0,
            0.0,
            5.0
        ),
        radius=1.5,
        minimum_y=0.0,
        maximum_y=4.0
    )

    world.models = [
        blocker
    ]

    target = enemies.enemies[0]
    target.position = Vector3(
        0.0,
        0.0,
        10.0
    )
    target.health = ENEMY_MAX_HEALTH
    target.active = True
    target.update_model()

    for other_enemy in enemies.enemies[1:]:
        other_enemy.active = False

    projectile = Projectile(
        position=Vector3(
            0.0,
            1.0,
            0.0
        ),
        direction=Vector3(
            0.0,
            0.0,
            1.0
        )
    )

    projectile.previous_position = Vector3(
        0.0,
        1.0,
        0.0
    )

    projectile.position = Vector3(
        0.0,
        1.0,
        12.0
    )

    weapon.projectiles.append(
        projectile
    )

    combat = CombatManager(
        player,
        weapon,
        player_combat,
        enemies,
        world
    )

    combat.resolve_player_projectiles()

    return (
        not projectile.active
        and
        target.health ==
        ENEMY_MAX_HEALTH
        and
        len(combat.impacts) == 1
    )


def test_enemy_projectile_blocked_by_scenery():
    player = PlayerTank()
    weapon = PlayerWeapon()
    player_combat = PlayerCombatState()
    enemies = EnemyManager()
    world = BattlezoneWorld()

    blocker = create_test_solid_model(
        position=Vector3(
            0.0,
            0.0,
            5.0
        ),
        radius=1.5,
        minimum_y=0.0,
        maximum_y=4.0
    )

    world.models = [
        blocker
    ]

    projectile = Projectile(
        position=Vector3(
            0.0,
            PLAYER_EYE_HEIGHT,
            10.0
        ),
        direction=Vector3(
            0.0,
            0.0,
            -1.0
        ),
        owner=PROJECTILE_OWNER_ENEMY
    )

    projectile.previous_position = Vector3(
        0.0,
        PLAYER_EYE_HEIGHT,
        10.0
    )

    projectile.position = Vector3(
        0.0,
        PLAYER_EYE_HEIGHT,
        0.0
    )

    enemies.projectiles = [
        projectile
    ]

    combat = CombatManager(
        player,
        weapon,
        player_combat,
        enemies,
        world
    )

    combat.resolve_enemy_projectiles()

    return (
        not projectile.active
        and
        player_combat.health ==
        PLAYER_MAX_HEALTH
        and
        len(combat.impacts) == 1
    )


# ============================================================
# STAGE 10 TESTS
# ============================================================

def test_radar_forward_position():
    radar_x, radar_y, distance, inside = (
        world_to_radar_coordinates(
            player_position=Vector3(),
            player_heading=0.0,
            object_position=Vector3(
                0.0,
                0.0,
                35.0
            ),
            radar_range=70.0,
            radar_radius=70.0
        )
    )

    return (
        approximately_equal(
            radar_x,
            0.0
        )
        and
        approximately_equal(
            radar_y,
            -35.0
        )
        and
        approximately_equal(
            distance,
            35.0
        )
        and
        inside
    )


def test_radar_rotates_with_player():
    radar_x, radar_y, distance, inside = (
        world_to_radar_coordinates(
            player_position=Vector3(),
            player_heading=90.0,
            object_position=Vector3(
                35.0,
                0.0,
                0.0
            ),
            radar_range=70.0,
            radar_radius=70.0
        )
    )

    return (
        approximately_equal(
            radar_x,
            0.0
        )
        and
        approximately_equal(
            radar_y,
            -35.0
        )
        and
        inside
    )


def test_radar_detects_outside_range():
    radar_x, radar_y, distance, inside = (
        world_to_radar_coordinates(
            Vector3(),
            0.0,
            Vector3(
                0.0,
                0.0,
                80.0
            ),
            70.0,
            70.0
        )
    )

    return (
        not inside
        and
        approximately_equal(
            distance,
            80.0
        )
    )


def test_radar_clamps_to_edge():
    radar_x, radar_y = (
        clamp_radar_coordinates(
            100.0,
            0.0,
            70.0
        )
    )

    return (
        approximately_equal(
            radar_x,
            70.0
        )
        and
        approximately_equal(
            radar_y,
            0.0
        )
    )


def test_radar_range_defaults():
    radar = RadarSystem()

    return (
        radar.visible
        and
        radar.range_index ==
        RADAR_DEFAULT_RANGE_INDEX
        and
        approximately_equal(
            radar.current_range(),
            70.0
        )
    )


def test_radar_toggle():
    radar = RadarSystem()

    radar.toggle_visibility()

    hidden = (
        not radar.visible
    )

    radar.toggle_visibility()

    return (
        hidden
        and
        radar.visible
    )


def test_radar_increase_range():
    radar = RadarSystem()

    radar.increase_range()

    return approximately_equal(
        radar.current_range(),
        120.0
    )


def test_radar_decrease_range():
    radar = RadarSystem()

    radar.decrease_range()

    return approximately_equal(
        radar.current_range(),
        35.0
    )


def test_radar_range_limits():
    radar = RadarSystem()

    for _ in range(10):
        radar.increase_range()

    maximum_is_correct = (
        approximately_equal(
            radar.current_range(),
            120.0
        )
    )

    for _ in range(10):
        radar.decrease_range()

    minimum_is_correct = (
        approximately_equal(
            radar.current_range(),
            35.0
        )
    )

    return (
        maximum_is_correct
        and
        minimum_is_correct
    )


def test_radar_reset():
    radar = RadarSystem()

    radar.toggle_visibility()
    radar.increase_range()
    radar.reset()

    return (
        radar.visible
        and
        radar.range_index ==
        RADAR_DEFAULT_RANGE_INDEX
    )


def test_enemy_radar_state_colours():
    enemy = EnemyTank(
        position=Vector3()
    )

    enemy.set_state(
        ENEMY_STATE_CHASE
    )

    return (
        enemy_radar_colour(
            enemy,
            covered=False
        ) ==
        ENEMY_CHASE_COLOUR
        and
        enemy_radar_colour(
            enemy,
            covered=True
        ) ==
        RADAR_COVERED_COLOUR
    )


def test_projectile_closest_approach():
    forward_distance, separation = (
        projectile_closest_approach(
            projectile_position=Vector3(
                0.0,
                0.0,
                10.0
            ),
            projectile_direction=Vector3(
                0.0,
                0.0,
                -1.0
            ),
            target_position=Vector3()
        )
    )

    return (
        approximately_equal(
            forward_distance,
            10.0
        )
        and
        approximately_equal(
            separation,
            0.0
        )
    )


def test_incoming_projectile_threat():
    projectile = Projectile(
        position=Vector3(
            0.0,
            PLAYER_EYE_HEIGHT,
            20.0
        ),
        direction=Vector3(
            0.0,
            0.0,
            -1.0
        ),
        owner=PROJECTILE_OWNER_ENEMY
    )

    return projectile_threatens_player(
        projectile,
        Vector3()
    )


def test_outgoing_projectile_not_threat():
    projectile = Projectile(
        position=Vector3(
            0.0,
            PLAYER_EYE_HEIGHT,
            20.0
        ),
        direction=Vector3(
            0.0,
            0.0,
            1.0
        ),
        owner=PROJECTILE_OWNER_ENEMY
    )

    return not projectile_threatens_player(
        projectile,
        Vector3()
    )


def test_offset_projectile_not_threat():
    projectile = Projectile(
        position=Vector3(
            10.0,
            PLAYER_EYE_HEIGHT,
            20.0
        ),
        direction=Vector3(
            0.0,
            0.0,
            -1.0
        ),
        owner=PROJECTILE_OWNER_ENEMY
    )

    return not projectile_threatens_player(
        projectile,
        Vector3()
    )


def test_player_projectile_not_radar_threat():
    projectile = Projectile(
        position=Vector3(
            0.0,
            PLAYER_EYE_HEIGHT,
            20.0
        ),
        direction=Vector3(
            0.0,
            0.0,
            -1.0
        ),
        owner=PROJECTILE_OWNER_PLAYER
    )

    return not projectile_threatens_player(
        projectile,
        Vector3()
    )


def test_radar_enemy_contacts():
    player = PlayerTank()

    enemies = EnemyManager()
    world = BattlezoneWorld()
    radar = RadarSystem()

    contacts = radar.enemy_contacts(
        player,
        enemies,
        world
    )

    return (
        len(contacts) ==
        len(enemies.active_enemies())
        and
        all(
            "distance" in contact
            and
            "covered" in contact
            and
            "colour" in contact
            for contact in contacts
        )
    )


def test_radar_projectile_contacts():
    player = PlayerTank()
    enemies = EnemyManager()
    radar = RadarSystem()

    enemies.projectiles.append(
        Projectile(
            position=Vector3(
                0.0,
                PLAYER_EYE_HEIGHT,
                20.0
            ),
            direction=Vector3(
                0.0,
                0.0,
                -1.0
            ),
            owner=PROJECTILE_OWNER_ENEMY
        )
    )

    contacts = radar.projectile_contacts(
        player,
        enemies
    )

    return (
        len(contacts) == 1
        and
        contacts[0]["threatening"]
    )


def test_radar_incoming_projectiles():
    player = PlayerTank()
    enemies = EnemyManager()
    radar = RadarSystem()

    threatening = Projectile(
        position=Vector3(
            0.0,
            PLAYER_EYE_HEIGHT,
            20.0
        ),
        direction=Vector3(
            0.0,
            0.0,
            -1.0
        ),
        owner=PROJECTILE_OWNER_ENEMY
    )

    harmless = Projectile(
        position=Vector3(
            10.0,
            PLAYER_EYE_HEIGHT,
            20.0
        ),
        direction=Vector3(
            0.0,
            0.0,
            -1.0
        ),
        owner=PROJECTILE_OWNER_ENEMY
    )

    enemies.projectiles = [
        threatening,
        harmless,
    ]

    incoming = radar.incoming_projectiles(
        player,
        enemies
    )

    return (
        len(incoming) == 1
        and
        incoming[0] is threatening
    )

# ============================================================
# STAGE 11 TESTS
# ============================================================

def test_position_from_heading_forward():
    position = position_from_heading(
        Vector3(),
        0.0,
        10.0
    )

    return vectors_approximately_equal(
        position,
        Vector3(
            0.0,
            0.0,
            10.0
        )
    )


def test_position_from_heading_right():
    position = position_from_heading(
        Vector3(),
        90.0,
        10.0
    )

    return vectors_approximately_equal(
        position,
        Vector3(
            10.0,
            0.0,
            0.0
        )
    )


def test_circles_overlap():
    return circles_overlap(
        Vector3(),
        1.0,
        Vector3(
            1.5,
            0.0,
            0.0
        ),
        1.0
    )


def test_circles_do_not_overlap():
    return not circles_overlap(
        Vector3(),
        1.0,
        Vector3(
            3.0,
            0.0,
            0.0
        ),
        1.0
    )


def test_candidate_blocked_by_scenery():
    model = create_test_solid_model(
        position=Vector3(
            0.0,
            0.0,
            5.0
        ),
        radius=2.0
    )

    return not candidate_position_is_clear(
        position=Vector3(
            0.0,
            0.0,
            4.0
        ),
        tank_radius=1.0,
        solid_models=[
            model
        ]
    )


def test_candidate_clear_of_scenery():
    model = create_test_solid_model(
        position=Vector3(
            0.0,
            0.0,
            10.0
        ),
        radius=2.0
    )

    return candidate_position_is_clear(
        position=Vector3(),
        tank_radius=1.0,
        solid_models=[
            model
        ]
    )


def test_candidate_blocked_by_enemy():
    enemy = EnemyTank(
        position=Vector3(
            0.0,
            0.0,
            5.0
        )
    )

    return not candidate_position_is_clear(
        position=Vector3(
            0.0,
            0.0,
            4.0
        ),
        tank_radius=1.0,
        solid_models=[],
        enemies=[
            enemy
        ]
    )


def test_candidate_blocked_by_player():
    return not candidate_position_is_clear(
        position=Vector3(
            0.0,
            0.0,
            1.0
        ),
        tank_radius=1.0,
        solid_models=[],
        player_position=Vector3()
    )


def test_enemy_proposed_position():
    enemy = EnemyTank(
        position=Vector3(),
        heading=0.0,
        move_speed=4.0
    )

    proposed = enemy.proposed_position(
        0.5
    )

    return vectors_approximately_equal(
        proposed,
        Vector3(
            0.0,
            GROUND_Y,
            2.0
        )
    )


def test_enemy_heading_clear():
    enemy = EnemyTank(
        position=Vector3(),
        heading=0.0
    )

    return enemy.heading_is_clear(
        heading=0.0,
        solid_models=[],
        enemies=[
            enemy
        ],
        player_position=Vector3(
            20.0,
            0.0,
            20.0
        )
    )


def test_enemy_heading_blocked():
    enemy = EnemyTank(
        position=Vector3(),
        heading=0.0
    )

    model = create_test_solid_model(
        position=Vector3(
            0.0,
            0.0,
            ENEMY_AVOIDANCE_LOOKAHEAD
        ),
        radius=1.0
    )

    return not enemy.heading_is_clear(
        heading=0.0,
        solid_models=[
            model
        ],
        enemies=[
            enemy
        ],
        player_position=Vector3(
            20.0,
            0.0,
            20.0
        )
    )


def test_enemy_selects_clear_avoidance():
    enemy = EnemyTank(
        position=Vector3(),
        heading=0.0
    )

    blocker = create_test_solid_model(
        position=Vector3(
            0.0,
            0.0,
            ENEMY_AVOIDANCE_LOOKAHEAD
        ),
        radius=1.0
    )

    chosen = enemy.choose_avoidance_heading(
        desired_heading=0.0,
        solid_models=[
            blocker
        ],
        enemies=[
            enemy
        ],
        player_position=Vector3(
            20.0,
            0.0,
            20.0
        )
    )

    return (
        chosen is not None
        and
        not approximately_equal(
            chosen,
            0.0
        )
    )


def test_enemy_enters_avoidance():
    enemy = EnemyTank(
        position=Vector3()
    )

    enemy.set_state(
        ENEMY_STATE_CHASE
    )

    enemy.begin_avoidance(
        40.0
    )

    return (
        enemy.state ==
        ENEMY_STATE_AVOID
        and
        enemy.previous_state ==
        ENEMY_STATE_CHASE
        and
        approximately_equal(
            enemy.avoidance_heading,
            40.0
        )
    )


def test_enemy_finishes_avoidance():
    enemy = EnemyTank(
        position=Vector3()
    )

    enemy.set_state(
        ENEMY_STATE_CHASE
    )

    enemy.begin_avoidance(
        40.0
    )

    enemy.finish_avoidance()

    return (
        enemy.state ==
        ENEMY_STATE_CHASE
        and
        not enemy.blocked_last_frame
    )


def test_enemy_movement_blocked_by_scenery():
    """
    Confirm movement fails when scenery blocks both the forward route
    and the reverse escape route.
    """
    enemy = EnemyTank(
        position=Vector3(),
        heading=0.0,
        move_speed=4.0
    )

    forward_blocker = create_test_solid_model(
        position=Vector3(
            0.0,
            GROUND_Y,
            2.0
        ),
        radius=1.0
    )

    reverse_blocker = create_test_solid_model(
        position=Vector3(
            0.0,
            GROUND_Y,
            -2.0
        ),
        radius=1.0
    )

    original_position = (
        enemy.position.copy()
    )

    moved = enemy.move_with_collision(
        delta_time=0.5,
        solid_models=[
            forward_blocker,
            reverse_blocker,
        ],
        enemies=[
            enemy
        ],
        player_position=Vector3(
            20.0,
            GROUND_Y,
            20.0
        )
    )

    return (
        not moved
        and
        enemy.blocked_last_frame
        and
        vectors_approximately_equal(
            enemy.position,
            original_position
        )
    )


def test_enemy_movement_succeeds_when_clear():
    enemy = EnemyTank(
        position=Vector3(),
        heading=0.0,
        move_speed=4.0
    )

    moved = enemy.move_with_collision(
        delta_time=0.5,
        solid_models=[],
        enemies=[
            enemy
        ],
        player_position=Vector3(
            20.0,
            0.0,
            20.0
        )
    )

    return (
        moved
        and
        vectors_approximately_equal(
            enemy.position,
            Vector3(
                0.0,
                GROUND_Y,
                2.0
            )
        )
    )


def test_enemy_tanks_do_not_overlap():
    first = EnemyTank(
        position=Vector3()
    )

    second = EnemyTank(
        position=Vector3(
            0.0,
            0.0,
            2.0
        )
    )

    return tank_blocked_by_enemies(
        position=first.position,
        tank_radius=ENEMY_TANK_COLLISION_RADIUS,
        enemies=[
            first,
            second
        ],
        ignored_enemy=first
    )


def test_enemy_ignores_itself():
    enemy = EnemyTank(
        position=Vector3()
    )

    return not tank_blocked_by_enemies(
        position=enemy.position,
        tank_radius=ENEMY_TANK_COLLISION_RADIUS,
        enemies=[
            enemy
        ],
        ignored_enemy=enemy
    )


def test_avoidance_state_colour():
    enemy = EnemyTank(
        position=Vector3()
    )

    enemy.set_state(
        ENEMY_STATE_AVOID
    )

    enemy.update_model()

    return (
        enemy.model.colour ==
        ENEMY_AVOID_COLOUR
    )


def test_enemy_manager_avoidance_counts():
    manager = EnemyManager()

    manager.enemies[0].set_state(
        ENEMY_STATE_AVOID
    )

    manager.enemies[0].blocked_last_frame = (
        True
    )

    return (
        len(
            manager.avoiding_enemies()
        ) == 1
        and
        len(
            manager.blocked_enemies()
        ) == 1
    )

def test_enemy_reverses_from_blocker():
    enemy = EnemyTank(
        position=Vector3(
            0.0,
            GROUND_Y,
            0.0
        ),
        heading=0.0
    )

    blocker = create_test_solid_model(
        position=Vector3(
            0.0,
            GROUND_Y,
            2.0
        ),
        radius=1.0
    )

    original_z = enemy.position.z

    moved = enemy.move_with_collision(
        delta_time=0.5,
        solid_models=[
            blocker
        ],
        enemies=[
            enemy
        ],
        player_position=Vector3(
            20.0,
            GROUND_Y,
            20.0
        )
    )

    return (
        moved
        and
        enemy.position.z < original_z
        and
        not enemy.blocked_last_frame
    )


def test_enemy_spawn_positions_clear():
    world = BattlezoneWorld()
    manager = EnemyManager()

    solid_models = (
        world.solid_models()
    )

    invalid_spawns = []

    for index, enemy in enumerate(
            manager.enemies
    ):
        if not enemy_spawn_is_clear(
                enemy.spawn_position,
                solid_models
        ):
            invalid_spawns.append(
                index
            )

    if invalid_spawns:
        print(
            "       Invalid enemy spawn indexes: "
            f"{invalid_spawns}"
        )

    return len(invalid_spawns) == 0

def test_wave_enemies_do_not_auto_respawn():
    generator = random.Random(
        STAGE12_BASE_SEED + 1
    )

    scenery = generate_procedural_scenery(
        generator,
        1,
        Vector3()
    )

    enemies = generate_wave_enemies(
        generator,
        1,
        Vector3(),
        scenery
    )

    if not enemies:
        return False

    enemy = enemies[0]

    enemy.take_damage(
        enemy.maximum_health
    )

    enemy.update(
        ENEMY_RESPAWN_DELAY + 1.0,
        Vector3(),
        scenery,
        enemies
    )

    return (
        not enemy.active
        and
        not enemy.automatic_respawn
    )



# ============================================================
# STAGE 12 TESTS
# ============================================================

def test_enemy_count_for_wave():
    return (
        enemy_count_for_wave(1) == 3
        and
        enemy_count_for_wave(2) == 4
        and
        enemy_count_for_wave(20) ==
        ENEMIES_MAXIMUM_COUNT
    )


def test_scenery_count_for_wave():
    return (
        scenery_count_for_wave(1) ==
        SCENERY_COUNT_BASE
        and
        scenery_count_for_wave(3) ==
        SCENERY_COUNT_BASE + 4
        and
        scenery_count_for_wave(100) ==
        SCENERY_COUNT_MAXIMUM
    )


def test_wave_scaling_limits():
    return (
        wave_speed_multiplier(100) <=
        WAVE_MAXIMUM_SPEED_MULTIPLIER
        and
        wave_turn_multiplier(100) <=
        WAVE_MAXIMUM_TURN_MULTIPLIER
        and
        wave_fire_cooldown_multiplier(100) >=
        WAVE_MINIMUM_FIRE_MULTIPLIER
    )


def test_game_session_defaults():
    session = GameSession()

    return (
        session.state ==
        GAME_STATE_PLAYING
        and
        session.wave_number == 1
        and
        session.lives ==
        PLAYER_STARTING_LIVES
    )


def test_game_session_pause():
    session = GameSession()

    session.toggle_pause()

    paused = session.is_paused()

    session.toggle_pause()

    return (
        paused
        and
        session.is_playing()
    )


def test_game_session_loses_life():
    session = GameSession()

    session.player_destroyed()

    return (
        session.lives ==
        PLAYER_STARTING_LIVES - 1
        and
        session.state ==
        GAME_STATE_PLAYER_DESTROYED
    )


def test_game_session_game_over():
    session = GameSession()

    for _ in range(
            PLAYER_STARTING_LIVES
    ):
        session.state = GAME_STATE_PLAYING
        session.player_destroyed()

    return (
        session.lives == 0
        and
        session.state ==
        GAME_STATE_GAME_OVER
    )


def test_game_session_wave_advance():
    session = GameSession()

    session.begin_wave_complete()
    session.advance_wave()

    return (
        session.wave_number == 2
        and
        session.state ==
        GAME_STATE_PLAYING
    )


def test_same_wave_seed_repeats_scenery():
    first_generator = random.Random(
        STAGE12_BASE_SEED + 1
    )

    second_generator = random.Random(
        STAGE12_BASE_SEED + 1
    )

    first = generate_procedural_scenery(
        first_generator,
        1,
        Vector3()
    )

    second = generate_procedural_scenery(
        second_generator,
        1,
        Vector3()
    )

    if len(first) != len(second):
        return False

    return all(
        vectors_approximately_equal(
            first_model.position,
            second_model.position
        )
        and
        first_model.name ==
        second_model.name
        for first_model, second_model
        in zip(
            first,
            second
        )
    )


def test_different_wave_seed_changes_scenery():
    first = generate_procedural_scenery(
        random.Random(
            STAGE12_BASE_SEED + 1
        ),
        1,
        Vector3()
    )

    second = generate_procedural_scenery(
        random.Random(
            STAGE12_BASE_SEED + 2
        ),
        1,
        Vector3()
    )

    return any(
        not vectors_approximately_equal(
            first_model.position,
            second_model.position
        )
        for first_model, second_model
        in zip(
            first,
            second
        )
    )


def test_generated_scenery_clear_of_player():
    models = generate_procedural_scenery(
        random.Random(
            STAGE12_BASE_SEED + 1
        ),
        1,
        Vector3()
    )

    return all(
        horizontal_distance(
            model.position,
            Vector3()
        ) >=
        (
            model.collision_radius +
            SCENERY_PLAYER_CLEAR_RADIUS
        )
        for model in models
    )


def test_generated_scenery_separated():
    models = generate_procedural_scenery(
        random.Random(
            STAGE12_BASE_SEED + 1
        ),
        1,
        Vector3()
    )

    for first_index in range(
            len(models)
    ):
        for second_index in range(
                first_index + 1,
                len(models)
        ):
            first = models[
                first_index
            ]

            second = models[
                second_index
            ]

            required_distance = (
                first.collision_radius +
                second.collision_radius +
                SCENERY_EDGE_SEPARATION
            )

            if (
                horizontal_distance(
                    first.position,
                    second.position
                ) <
                required_distance
            ):
                return False

    return True


def test_generated_enemy_spawns_clear():
    generator = random.Random(
        STAGE12_BASE_SEED + 1
    )

    scenery = generate_procedural_scenery(
        generator,
        1,
        Vector3()
    )

    enemies = generate_wave_enemies(
        generator,
        1,
        Vector3(),
        scenery
    )

    return all(
        not tank_blocked_by_models(
            enemy.position,
            ENEMY_TANK_COLLISION_RADIUS,
            scenery
        )
        for enemy in enemies
    )


def test_generated_enemies_have_patrols():
    generator = random.Random(
        STAGE12_BASE_SEED + 1
    )

    scenery = generate_procedural_scenery(
        generator,
        1,
        Vector3()
    )

    enemies = generate_wave_enemies(
        generator,
        1,
        Vector3(),
        scenery
    )

    return all(
        len(enemy.patrol_points) >= 1
        for enemy in enemies
    )


def test_first_twenty_waves_generate():
    for wave_number in range(
            1,
            21
    ):
        generator = random.Random(
            STAGE12_BASE_SEED +
            wave_number
        )

        scenery = generate_procedural_scenery(
            generator,
            wave_number,
            Vector3()
        )

        enemies = generate_wave_enemies(
            generator,
            wave_number,
            Vector3(),
            scenery
        )

        if not scenery:
            return False

        if not enemies:
            return False

        if any(
            tank_blocked_by_models(
                enemy.position,
                ENEMY_TANK_COLLISION_RADIUS,
                scenery
            )
            for enemy in enemies
        ):
            return False

    return True


# ============================================================
# MASTER TEST FUNCTION
# ============================================================

def run_stage12_tests():
    print()
    print("======================================")
    print("BATTLEZONE - STAGE 12 TESTS")
    print("======================================")

    tests = [
        (
            "Stage 2 core engine",
            test_stage2_core
        ),
        (
            "Player defaults",
            test_player_defaults
        ),
        (
            "Forward vector at heading 0",
            test_forward_vector_heading_zero
        ),
        (
            "Forward vector at heading 90",
            test_forward_vector_heading_90
        ),
        (
            "Forward vector at heading 180",
            test_forward_vector_heading_180
        ),
        (
            "Forward vector normalized",
            test_forward_vector_is_normalized
        ),
        (
            "Move forward",
            test_move_forward
        ),
        (
            "Move forward at heading 90",
            test_move_forward_at_90
        ),
        (
            "Move backward",
            test_move_backward
        ),
        (
            "Turn right",
            test_turn_right
        ),
        (
            "Turn left angle wrapping",
            test_turn_left_wraps
        ),
        (
            "Turn right angle wrapping",
            test_turn_right_wraps
        ),
        (
            "Delta-time independence",
            test_delta_time_independence
        ),
        (
            "Player reset",
            test_player_reset
        ),
        (
            "Camera matches player",
            test_camera_matches_player
        ),
        (
            "Camera view after turn",
            test_camera_view_after_turn
        ),
        (
            "World contains models",
            test_world_contains_models
        ),
        (
            "World models valid",
            test_world_models_valid
        ),
        (
            "World models stationary",
            test_world_models_stationary
        ),
        (
            "Clamp helper",
            test_clamp
        ),
        (
            "Colour conversion",
            test_colour_conversion
        ),
        (
            "Colour scaling",
            test_colour_scaling
        ),
        (
            "Near distance brightness",
            test_distance_brightness_near
        ),
        (
            "Far distance brightness",
            test_distance_brightness_far
        ),
        (
            "Midrange distance brightness",
            test_distance_brightness_midrange
        ),
        (
            "Ground grid valid",
            test_ground_grid_valid
        ),
        (
            "Ground grid is flat",
            test_ground_grid_is_flat
        ),
        (
            "Ground grid has longitudinal lines",
            test_ground_grid_contains_longitudinal_lines
        ),
        (
            "Ground grid has cross lines",
            test_ground_grid_contains_cross_lines
        ),
        (
            "Mountain range valid",
            test_mountain_range_valid
        ),
        (
            "Mountain range deterministic",
            test_mountain_range_deterministic
        ),
        (
            "Mountain seed changes terrain",
            test_mountain_range_changes_with_seed
        ),
        (
            "Rock model valid",
            test_rock_model_valid
        ),
        (
            "Model render-distance test",
            test_model_render_distance
        ),
        (
            "Stage 4 world contains terrain",
            test_stage4_world_contains_terrain
        ),
        (
            "Stage 4 world contains rocks",
            test_stage4_world_contains_rocks
        ),
        (
            "Stage 4 world models valid",
            test_stage4_world_models_valid
        ),
        (
        "Projectile defaults",
        test_projectile_defaults
        ),
        (
            "Projectile direction normalized",
            test_projectile_direction_normalized
        ),
        (
            "Projectile moves forward",
            test_projectile_moves_forward
        ),
        (
            "Projectile delta-time independence",
            test_projectile_delta_time_independence
        ),
        (
            "Projectile updates model position",
            test_projectile_updates_model_position
        ),
        (
            "Projectile expires",
            test_projectile_expires
        ),
        (
            "Expired projectile remains stationary",
            test_projectile_does_not_move_after_expiry
        ),
        (
            "Projectile model valid",
            test_projectile_model_valid
        ),
        (
            "Weapon starts ready",
            test_weapon_starts_ready
        ),
        (
            "Weapon fires projectile",
            test_weapon_fires_projectile
        ),
        (
            "Weapon muzzle position",
            test_weapon_muzzle_position
        ),
        (
            "Weapon follows player heading",
            test_weapon_fires_in_player_direction
        ),
        (
            "Weapon cooldown blocks firing",
            test_weapon_cooldown_blocks_firing
        ),
        (
            "Weapon cooldown recovers",
            test_weapon_cooldown_recovers
        ),
        (
            "Weapon removes expired projectiles",
            test_weapon_removes_expired_projectiles
        ),
        (
            "Weapon muzzle flash",
            test_weapon_muzzle_flash
        ),
        (
            "Weapon reset",
            test_weapon_reset
        ),
        (
            "Heading towards forward position",
            test_heading_to_position_forward
        ),
        (
            "Heading towards right position",
            test_heading_to_position_right
        ),
        (
            "Shortest angle difference",
            test_shortest_angle_difference
        ),
        (
            "Move angle towards target",
            test_move_angle_towards
        ),
        (
            "Enemy tank model valid",
            test_enemy_model_valid
        ),
        (
            "Enemy defaults",
            test_enemy_defaults
        ),
        (
            "Enemy forward vector",
            test_enemy_forward_vector
        ),
        (
            "Enemy moves forward",
            test_enemy_moves_forward
        ),
        (
            "Enemy turns gradually",
            test_enemy_turns_gradually
        ),
        (
            "Enemy advances waypoint",
            test_enemy_advances_waypoint
        ),
        (
            "Enemy model tracks state",
            test_enemy_model_tracks_state
        ),
        (
            "Enemy stops near player",
            test_enemy_stops_near_player
        ),
        (
            "Enemy manager creates enemies",
            test_enemy_manager_creates_enemies
        ),
        (
            "Enemy manager models valid",
            test_enemy_manager_models_valid
        ),
        (
            "Enemy manager reset",
            test_enemy_manager_reset
        ),
        (
            "Horizontal distance",
            test_horizontal_distance
        ),
        (
            "Absolute heading difference",
            test_absolute_heading_difference
        ),
        (
            "Position inside field of view",
            test_position_inside_field_of_view
        ),
        (
            "Position outside field of view",
            test_position_outside_field_of_view
        ),
        (
            "Enemy starts patrolling",
            test_enemy_starts_patrolling
        ),
        (
            "Enemy detects player",
            test_enemy_detects_player
        ),
        (
            "Enemy ignores player behind",
            test_enemy_does_not_detect_behind
        ),
        (
            "Enemy chases player",
            test_enemy_chases_player
        ),
        (
            "Enemy enters aim state",
            test_enemy_enters_aim_state
        ),
        (
            "Enemy returns to chase",
            test_enemy_returns_to_chase
        ),
        (
            "Enemy enters search state",
            test_enemy_enters_search_state
        ),
        (
            "Enemy search expires",
            test_enemy_search_expires
        ),
        (
            "Enemy remembers player",
            test_enemy_remembers_player
        ),
        (
            "Enemy state colours",
            test_enemy_state_colours
        ),
        (
            "Enemy manager reports alert",
            test_enemy_manager_reports_alert
        ),
        (
            "Enemy reset returns to patrol",
            test_enemy_reset_returns_to_patrol
        ),
        (
            "Projectile ownership",
            test_projectile_ownership
        ),
        (
            "Position collision",
            test_positions_collide
        ),
        (
            "Player combat defaults",
            test_player_combat_defaults
        ),
        (
            "Player takes damage",
            test_player_takes_damage
        ),
        (
            "Player invulnerability",
            test_player_invulnerability
        ),
        (
            "Player invulnerability expires",
            test_player_invulnerability_expires
        ),
        (
            "Player score",
            test_player_score
        ),
        (
            "Enemy takes damage",
            test_enemy_takes_damage
        ),
        (
            "Enemy destroyed",
            test_enemy_destroyed
        ),
        (
            "Enemy respawns",
            test_enemy_respawns
        ),
        (
            "Enemy creates projectile",
            test_enemy_creates_projectile
        ),
        (
            "Enemy fire cooldown",
            test_enemy_fire_cooldown
        ),
        (
            "Explosion expands",
            test_explosion_expands
        ),
        (
            "Explosion expires",
            test_explosion_expires
        ),
        (
            "Player projectile hits enemy",
            test_player_projectile_hits_enemy
        ),
        (
            "Player destroys enemy",
            test_player_destroys_enemy
        ),
        (
            "Enemy projectile hits player",
            test_enemy_projectile_hits_player
        ),
        (
            "Combat reset",
            test_combat_reset
        ),        
        
        (
            "Segment-circle collision",
            test_segment_circle_collision
        ),
        (
            "Segment-circle miss",
            test_segment_circle_miss
        ),
        (
            "Vertical-cylinder height",
            test_vertical_cylinder_height
        ),
        (
            "Swept projectile position",
            test_swept_projectile_position
        ),
        (
            "Nearest scenery collision",
            test_nearest_scenery_collision
        ),
        (
            "Scenery blocks line of sight",
            test_scenery_blocks_line_of_sight
        ),
        (
            "Non-solid model does not block",
            test_non_solid_does_not_block
        ),
        (
            "World has solid scenery",
            test_world_has_solid_scenery
        ),
        (
            "Ground grid is not solid",
            test_grid_is_not_solid
        ),
        (
            "Tank blocked by scenery",
            test_tank_blocked_by_scenery
        ),
        (
            "Tank clear of scenery",
            test_tank_clear_of_scenery
        ),
        (
            "Impact expands",
            test_impact_expands
        ),
        (
            "Impact expires",
            test_impact_expires
        ),
        (
            "Player projectile hits scenery first",
            test_player_projectile_hits_scenery_first
        ),
        (
            "Enemy projectile blocked by scenery",
            test_enemy_projectile_blocked_by_scenery
        ),        
        (
            "Radar forward position",
            test_radar_forward_position
        ),
        (
            "Radar rotates with player",
            test_radar_rotates_with_player
        ),
        (
            "Radar detects outside range",
            test_radar_detects_outside_range
        ),
        (
            "Radar clamps to edge",
            test_radar_clamps_to_edge
        ),
        (
            "Radar range defaults",
            test_radar_range_defaults
        ),
        (
            "Radar visibility toggle",
            test_radar_toggle
        ),
        (
            "Radar increases range",
            test_radar_increase_range
        ),
        (
            "Radar decreases range",
            test_radar_decrease_range
        ),
        (
            "Radar range limits",
            test_radar_range_limits
        ),
        (
            "Radar reset",
            test_radar_reset
        ),
        (
            "Enemy radar state colours",
            test_enemy_radar_state_colours
        ),
        (
            "Projectile closest approach",
            test_projectile_closest_approach
        ),
        (
            "Incoming projectile threat",
            test_incoming_projectile_threat
        ),
        (
            "Outgoing projectile not threat",
            test_outgoing_projectile_not_threat
        ),
        (
            "Offset projectile not threat",
            test_offset_projectile_not_threat
        ),
        (
            "Player projectile not radar threat",
            test_player_projectile_not_radar_threat
        ),
        (
            "Radar enemy contacts",
            test_radar_enemy_contacts
        ),
        (
            "Radar projectile contacts",
            test_radar_projectile_contacts
        ),
        (
            "Radar incoming projectile list",
            test_radar_incoming_projectiles
        ),       
        
        (
            "Position from heading forward",
            test_position_from_heading_forward
        ),
        (
            "Position from heading right",
            test_position_from_heading_right
        ),
        (
            "Collision circles overlap",
            test_circles_overlap
        ),
        (
            "Collision circles do not overlap",
            test_circles_do_not_overlap
        ),
        (
            "Candidate blocked by scenery",
            test_candidate_blocked_by_scenery
        ),
        (
            "Candidate clear of scenery",
            test_candidate_clear_of_scenery
        ),
        (
            "Candidate blocked by enemy",
            test_candidate_blocked_by_enemy
        ),
        (
            "Candidate blocked by player",
            test_candidate_blocked_by_player
        ),
        (
            "Enemy proposed position",
            test_enemy_proposed_position
        ),
        (
            "Enemy heading clear",
            test_enemy_heading_clear
        ),
        (
            "Enemy heading blocked",
            test_enemy_heading_blocked
        ),
        (
            "Enemy selects clear avoidance",
            test_enemy_selects_clear_avoidance
        ),
        (
            "Enemy enters avoidance",
            test_enemy_enters_avoidance
        ),
        (
            "Enemy finishes avoidance",
            test_enemy_finishes_avoidance
        ),
        (
            "Enemy movement blocked by scenery",
            test_enemy_movement_blocked_by_scenery
        ),
        (
            "Enemy movement succeeds when clear",
            test_enemy_movement_succeeds_when_clear
        ),
        (
            "Enemy tanks do not overlap",
            test_enemy_tanks_do_not_overlap
        ),
        (
            "Enemy ignores itself",
            test_enemy_ignores_itself
        ),
        (
            "Avoidance state colour",
            test_avoidance_state_colour
        ),
        (
            "Enemy manager avoidance counts",
            test_enemy_manager_avoidance_counts
        ),        
        (
            "Enemy reverses from blocker",
            test_enemy_reverses_from_blocker
        ),   
        
        (
            "Enemy spawn positions clear",
            test_enemy_spawn_positions_clear
        ),        


        (
            "Wave enemies do not auto-respawn",
            test_wave_enemies_do_not_auto_respawn
        ),

        (
            "Enemy count for wave",
            test_enemy_count_for_wave
        ),
        (
            "Scenery count for wave",
            test_scenery_count_for_wave
        ),
        (
            "Wave scaling limits",
            test_wave_scaling_limits
        ),
        (
            "Game session defaults",
            test_game_session_defaults
        ),
        (
            "Game session pause",
            test_game_session_pause
        ),
        (
            "Game session loses life",
            test_game_session_loses_life
        ),
        (
            "Game session game over",
            test_game_session_game_over
        ),
        (
            "Game session wave advance",
            test_game_session_wave_advance
        ),
        (
            "Same wave seed repeats scenery",
            test_same_wave_seed_repeats_scenery
        ),
        (
            "Different wave seed changes scenery",
            test_different_wave_seed_changes_scenery
        ),
        (
            "Generated scenery clear of player",
            test_generated_scenery_clear_of_player
        ),
        (
            "Generated scenery separated",
            test_generated_scenery_separated
        ),
        (
            "Generated enemy spawns clear",
            test_generated_enemy_spawns_clear
        ),
        (
            "Generated enemies have patrols",
            test_generated_enemies_have_patrols
        ),
        (
            "First twenty waves generate",
            test_first_twenty_waves_generate
        ),
        
    ]

    passed = 0
    failed = 0

    for name, test_function in tests:
        try:
            result = test_function()

        except Exception as error:
            print(
                f"ERROR: {name}\n"
                f"       "
                f"{type(error).__name__}: "
                f"{error}"
            )

            failed += 1
            continue

        if print_test_result(
                name,
                result
        ):
            passed += 1
        else:
            failed += 1

    print()
    print("--------------------------------------")
    print(f"Tests passed: {passed}")
    print(f"Tests failed: {failed}")
    print("--------------------------------------")

    if failed == 0:
        print(
            "STAGE 12 COMPLETE - "
            "waves, lives and procedural battlefields "
            "working correctly"
        )
    else:
        print(
            "STAGE 12 NOT COMPLETE - "
            "fix failing tests before continuing"
        )

    print("======================================")
    print()

    return failed == 0



# ============================================================
# STAGE 4 TESTS
# ============================================================

def test_clamp():
    return (
        approximately_equal(
            clamp(5.0, 0.0, 10.0),
            5.0
        )
        and
        approximately_equal(
            clamp(-2.0, 0.0, 10.0),
            0.0
        )
        and
        approximately_equal(
            clamp(12.0, 0.0, 10.0),
            10.0
        )
    )


def test_colour_conversion():
    red, green, blue = hex_colour_to_rgb(
        "#00ff55"
    )

    return (
        red == 0
        and
        green == 255
        and
        blue == 85
        and
        rgb_to_hex(
            red,
            green,
            blue
        ) == "#00ff55"
    )


def test_colour_scaling():
    return (
        scale_colour(
            "#00ff00",
            1.0
        ) == "#00ff00"
        and
        scale_colour(
            "#00ff00",
            0.0
        ) == "#000000"
        and
        scale_colour(
            "#ffffff",
            0.5
        ) == "#7f7f7f"
    )


def test_distance_brightness_near():
    return approximately_equal(
        distance_brightness(
            10.0
        ),
        1.0
    )


def test_distance_brightness_far():
    return approximately_equal(
        distance_brightness(
            DIM_DISTANCE
        ),
        0.22
    )


def test_distance_brightness_midrange():
    brightness = distance_brightness(
        (
            FULL_BRIGHT_DISTANCE +
            DIM_DISTANCE
        ) / 2.0
    )

    return (
        brightness < 1.0
        and
        brightness > 0.22
    )


def test_ground_grid_valid():
    grid = create_ground_grid_model()

    return (
        grid.validate()
        and
        grid.name == "Ground Grid"
        and
        len(grid.vertices) > 0
        and
        len(grid.edges) > 0
    )


def test_ground_grid_is_flat():
    grid = create_ground_grid_model()

    return all(
        approximately_equal(
            vertex.y,
            GROUND_Y
        )
        for vertex in grid.vertices
    )


def test_ground_grid_contains_longitudinal_lines():
    grid = create_ground_grid_model()

    for start_index, end_index in grid.edges:
        start = grid.vertices[
            start_index
        ]

        end = grid.vertices[
            end_index
        ]

        if (
                approximately_equal(
                    start.x,
                    end.x
                )
                and
                not approximately_equal(
                    start.z,
                    end.z
                )
        ):
            return True

    return False


def test_ground_grid_contains_cross_lines():
    grid = create_ground_grid_model()

    for start_index, end_index in grid.edges:
        start = grid.vertices[
            start_index
        ]

        end = grid.vertices[
            end_index
        ]

        if (
                approximately_equal(
                    start.z,
                    end.z
                )
                and
                not approximately_equal(
                    start.x,
                    end.x
                )
        ):
            return True

    return False


def test_mountain_range_valid():
    mountains = create_mountain_range_model()

    return (
        mountains.validate()
        and
        mountains.name == "Mountain Range"
        and
        len(mountains.vertices) >
        MOUNTAIN_SEGMENTS
        and
        len(mountains.edges) >=
        MOUNTAIN_SEGMENTS
    )


def test_mountain_range_deterministic():
    first = create_mountain_range_model(
        seed=123
    )

    second = create_mountain_range_model(
        seed=123
    )

    if len(first.vertices) != len(second.vertices):
        return False

    return all(
        vectors_approximately_equal(
            first_vertex,
            second_vertex
        )
        for first_vertex, second_vertex
        in zip(
            first.vertices,
            second.vertices
        )
    )


def test_mountain_range_changes_with_seed():
    first = create_mountain_range_model(
        seed=123
    )

    second = create_mountain_range_model(
        seed=456
    )

    comparable_count = min(
        MOUNTAIN_SEGMENTS + 1,
        len(first.vertices),
        len(second.vertices)
    )

    return any(
        not vectors_approximately_equal(
            first.vertices[index],
            second.vertices[index]
        )
        for index in range(
            comparable_count
        )
    )


def test_rock_model_valid():
    rock = create_rock_model(
        position=Vector3(
            4.0,
            0.0,
            20.0
        )
    )

    return (
        rock.validate()
        and
        rock.name == "Rock"
        and
        len(rock.vertices) == 7
        and
        len(rock.edges) == 11
    )


def test_model_render_distance():
    model = create_cube_model(
        position=Vector3(
            0.0,
            0.0,
            10.0
        )
    )

    model.maximum_render_distance = 20.0

    near_position = Vector3(
        0.0,
        0.0,
        0.0
    )

    far_position = Vector3(
        0.0,
        0.0,
        -20.0
    )

    return (
        model.is_within_render_distance(
            near_position
        )
        and
        not model.is_within_render_distance(
            far_position
        )
    )


def test_stage4_world_contains_terrain():
    world = BattlezoneWorld()

    return (
        world.model_named(
            "Ground Grid"
        ) is not None
        and
        world.model_named(
            "Mountain Range"
        ) is not None
    )


def test_stage4_world_contains_rocks():
    world = BattlezoneWorld()

    return any(
        model.name == "Rock"
        for model in world.models
    )


def test_stage4_world_models_valid():
    world = BattlezoneWorld()

    return world.valid_models()



# ============================================================
# STAGE 5 TESTS
# ============================================================

def test_projectile_defaults():
    projectile = Projectile(
        position=Vector3(),
        direction=Vector3(
            0.0,
            0.0,
            1.0
        )
    )

    return (
        projectile.active
        and
        approximately_equal(
            projectile.age,
            0.0
        )
        and
        approximately_equal(
            projectile.speed,
            PROJECTILE_SPEED
        )
        and
        approximately_equal(
            projectile.lifetime,
            PROJECTILE_LIFETIME
        )
    )


def test_projectile_direction_normalized():
    projectile = Projectile(
        position=Vector3(),
        direction=Vector3(
            10.0,
            0.0,
            10.0
        )
    )

    return approximately_equal(
        projectile.direction.magnitude(),
        1.0
    )


def test_projectile_moves_forward():
    projectile = Projectile(
        position=Vector3(),
        direction=Vector3(
            0.0,
            0.0,
            1.0
        ),
        speed=20.0
    )

    projectile.update(
        0.5
    )

    expected = Vector3(
        0.0,
        0.0,
        10.0
    )

    return vectors_approximately_equal(
        projectile.position,
        expected
    )


def test_projectile_delta_time_independence():
    first = Projectile(
        position=Vector3(),
        direction=Vector3(
            0.0,
            0.0,
            1.0
        ),
        speed=20.0
    )

    second = Projectile(
        position=Vector3(),
        direction=Vector3(
            0.0,
            0.0,
            1.0
        ),
        speed=20.0
    )

    first.update(
        1.0
    )

    for _ in range(10):
        second.update(
            0.1
        )

    return vectors_approximately_equal(
        first.position,
        second.position
    )


def test_projectile_updates_model_position():
    projectile = Projectile(
        position=Vector3(
            1.0,
            2.0,
            3.0
        ),
        direction=Vector3(
            0.0,
            0.0,
            1.0
        ),
        speed=10.0
    )

    projectile.update(
        0.5
    )

    return vectors_approximately_equal(
        projectile.model.position,
        projectile.position
    )


def test_projectile_expires():
    projectile = Projectile(
        position=Vector3(),
        direction=Vector3(
            0.0,
            0.0,
            1.0
        ),
        lifetime=1.0
    )

    projectile.update(
        1.0
    )

    return not projectile.active


def test_projectile_does_not_move_after_expiry():
    projectile = Projectile(
        position=Vector3(),
        direction=Vector3(
            0.0,
            0.0,
            1.0
        ),
        lifetime=0.5,
        speed=10.0
    )

    projectile.update(
        0.5
    )

    expired_position = (
        projectile.position.copy()
    )

    projectile.update(
        1.0
    )

    return vectors_approximately_equal(
        projectile.position,
        expired_position
    )


def test_projectile_model_valid():
    projectile = Projectile(
        position=Vector3(),
        direction=Vector3(
            0.0,
            0.0,
            1.0
        )
    )

    return (
        projectile.model.validate()
        and
        projectile.model.name ==
        "Projectile"
        and
        len(projectile.model.vertices) == 6
        and
        len(projectile.model.edges) == 11
    )


def test_weapon_starts_ready():
    weapon = PlayerWeapon()

    return (
        weapon.can_fire()
        and
        len(weapon.projectiles) == 0
        and
        weapon.shots_fired == 0
    )


def test_weapon_fires_projectile():
    weapon = PlayerWeapon()

    player = PlayerTank()

    projectile = weapon.fire(
        player
    )

    return (
        projectile is not None
        and
        len(weapon.projectiles) == 1
        and
        weapon.shots_fired == 1
        and
        projectile.active
    )


def test_weapon_muzzle_position():
    weapon = PlayerWeapon()

    player = PlayerTank(
        position=Vector3(
            10.0,
            0.0,
            20.0
        ),
        heading=0.0
    )

    muzzle = (
        weapon.calculate_muzzle_position(
            player
        )
    )

    expected = Vector3(
        10.0,
        PLAYER_MUZZLE_HEIGHT,
        20.0 +
        PLAYER_MUZZLE_DISTANCE
    )

    return vectors_approximately_equal(
        muzzle,
        expected
    )


def test_weapon_fires_in_player_direction():
    weapon = PlayerWeapon()

    player = PlayerTank(
        heading=90.0
    )

    projectile = weapon.fire(
        player
    )

    expected = Vector3(
        1.0,
        0.0,
        0.0
    )

    return vectors_approximately_equal(
        projectile.direction,
        expected
    )


def test_weapon_cooldown_blocks_firing():
    weapon = PlayerWeapon(
        cooldown=0.5
    )

    player = PlayerTank()

    first = weapon.fire(
        player
    )

    second = weapon.fire(
        player
    )

    return (
        first is not None
        and
        second is None
        and
        len(weapon.projectiles) == 1
        and
        weapon.shots_fired == 1
    )


def test_weapon_cooldown_recovers():
    weapon = PlayerWeapon(
        cooldown=0.5
    )

    player = PlayerTank()

    first = weapon.fire(
        player
    )

    weapon.update(
        0.5
    )

    second = weapon.fire(
        player
    )

    return (
        first is not None
        and
        second is not None
        and
        len(weapon.projectiles) == 2
        and
        weapon.shots_fired == 2
    )


def test_weapon_removes_expired_projectiles():
    weapon = PlayerWeapon()

    player = PlayerTank()

    projectile = weapon.fire(
        player
    )

    projectile.lifetime = 0.1

    weapon.update(
        0.1
    )

    return (
        len(weapon.projectiles) == 0
    )


def test_weapon_muzzle_flash():
    weapon = PlayerWeapon()

    player = PlayerTank()

    weapon.fire(
        player
    )

    flash_started = (
        weapon.muzzle_flash_active()
    )

    weapon.update(
        MUZZLE_FLASH_DURATION
    )

    flash_finished = (
        not weapon.muzzle_flash_active()
    )

    return (
        flash_started
        and
        flash_finished
    )


def test_weapon_reset():
    weapon = PlayerWeapon()

    player = PlayerTank()

    weapon.fire(
        player
    )

    weapon.reset()

    return (
        len(weapon.projectiles) == 0
        and
        weapon.shots_fired == 0
        and
        weapon.can_fire()
        and
        not weapon.muzzle_flash_active()
    )

# ============================================================
# START GUI
# ============================================================

def start_gui():
    root = tk.Tk()

    BattlezoneStage12App(
        root
    )

    root.mainloop()


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    tests_passed = run_stage12_tests()

    if tests_passed:
        start_gui()
    else:
        print(
            "GUI not started because one or more "
            "Stage 12 tests failed."
        )

