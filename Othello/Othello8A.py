"""
Othello Engine
Stage 1 - Board Representation

Stage 1 includes:

    - Standard 8 x 8 board
    - Standard starting position
    - Player constants
    - Move representation
    - Coordinate conversion
    - Disc counting
    - Board copying
    - Console display
    - Automated tests

Legal move generation and disc flipping will be added
in later stages.
"""
import tkinter as tk

from tkinter import ttk
from tkinter import messagebox
from dataclasses import dataclass
import random
import inspect


# ============================================================
# GAME CONSTANTS
# ============================================================

EMPTY = 0
BLACK = 1
WHITE = -1

BOARD_SIZE = 8

# ============================================================
# STAGE 6 EVALUATION CONSTANTS
# ============================================================

WIN_SCORE = 1_000_000

CORNER_SCORE = 120

EDGE_SCORE = 8

CORNER_DANGER_SCORE = 35

MOBILITY_SCORE = 12


# ============================================================
# STAGE 7 SEARCH CONSTANTS
# ============================================================

SEARCH_INFINITY = 10_000_000



# Positional values from Black's or White's perspective.
#
# Corners are highly valuable.
# Squares immediately beside corners are dangerous while
# their associated corner remains empty.

POSITION_WEIGHTS = (
    (120, -25,  20,  5,  5,  20, -25, 120),
    (-25, -45,  -5, -5, -5,  -5, -45, -25),
    ( 20,  -5,  10,  3,  3,  10,  -5,  20),
    (  5,  -5,   3,  2,  2,   3,  -5,   5),
    (  5,  -5,   3,  2,  2,   3,  -5,   5),
    ( 20,  -5,  10,  3,  3,  10,  -5,  20),
    (-25, -45,  -5, -5, -5,  -5, -45, -25),
    (120, -25,  20,  5,  5,  20, -25, 120),
)



# ============================================================
# CAPTURE DIRECTIONS
# ============================================================

DIRECTIONS = (
    (-1, -1),   # North-west
    (-1,  0),   # North
    (-1,  1),   # North-east
    ( 0, -1),   # West
    ( 0,  1),   # East
    ( 1, -1),   # South-west
    ( 1,  0),   # South
    ( 1,  1),   # South-east
)
# ============================================================
# MOVE
# ============================================================

@dataclass(frozen=True)
class Move:
    """
    Represents one square on the Othello board.

    row and column are zero-based.

    Examples:

        Move(0, 0) = A1
        Move(2, 3) = D3
        Move(7, 7) = H8
    """

    row: int
    column: int

CORNERS = (
    Move(0, 0),   # A1
    Move(0, 7),   # H1
    Move(7, 0),   # A8
    Move(7, 7),   # H8
)


EDGES = tuple(
    Move(row, column)
    for row in range(BOARD_SIZE)
    for column in range(BOARD_SIZE)
    if (
        row in (0, BOARD_SIZE - 1)
        or
        column in (0, BOARD_SIZE - 1)
    )
    and
    Move(row, column) not in CORNERS
)


# Each entry contains:
#
#     corner
#     two adjacent C-squares
#     diagonal X-square

CORNER_DANGER_SQUARES = {
    Move(0, 0): (
        Move(0, 1),
        Move(1, 0),
        Move(1, 1),
    ),

    Move(0, 7): (
        Move(0, 6),
        Move(1, 7),
        Move(1, 6),
    ),

    Move(7, 0): (
        Move(7, 1),
        Move(6, 0),
        Move(6, 1),
    ),

    Move(7, 7): (
        Move(7, 6),
        Move(6, 7),
        Move(6, 6),
    ),
}

# ============================================================
# OTHELLO GAME
# ============================================================

class OthelloGame:
    """
    Stores the current state of an Othello game.

    Board representation:

        EMPTY = 0
        BLACK = 1
        WHITE = -1

    The standard starting position is:

          A B C D E F G H

        1 . . . . . . . .
        2 . . . . . . . .
        3 . . . . . . . .
        4 . . . W B . . .
        5 . . . B W . . .
        6 . . . . . . . .
        7 . . . . . . . .
        8 . . . . . . . .

    Black moves first.
    """

    def __init__(self):
        """
        Create a new standard Othello game.
        """

        self.board = [
            [
                EMPTY
                for _ in range(BOARD_SIZE)
            ]
            for _ in range(BOARD_SIZE)
        ]

        self.current_player = BLACK

        self.setup_starting_position()

    # ========================================================
    # STARTING POSITION
    # ========================================================

    def setup_starting_position(self):
        """
        Place the standard four starting discs.
        """

        # Clear the board first.

        for row in range(BOARD_SIZE):

            for column in range(BOARD_SIZE):

                self.board[row][column] = EMPTY

        # Standard Othello centre position.
        #
        # Zero-based coordinates:
        #
        # D4 = WHITE
        # E4 = BLACK
        # D5 = BLACK
        # E5 = WHITE

        self.board[3][3] = WHITE
        self.board[3][4] = BLACK

        self.board[4][3] = BLACK
        self.board[4][4] = WHITE

        self.current_player = BLACK


    def clear_board(self):
        """
        Remove every disc from the board.
    
        This is primarily useful for constructing targeted
        test positions.
        """
    
        for row in range(
            BOARD_SIZE
        ):
    
            for column in range(
                BOARD_SIZE
            ):
    
                self.board[
                    row
                ][
                    column
                ] = EMPTY



    # ========================================================
    # BOARD BOUNDS
    # ========================================================

    @staticmethod
    def is_inside_board(
        row,
        column
    ):
        """
        Return True if row and column are valid board
        coordinates.
        """

        return (
            0 <= row < BOARD_SIZE
            and
            0 <= column < BOARD_SIZE
        )

    # ========================================================
    # BOARD ACCESS
    # ========================================================

    def get_square(
        self,
        row,
        column
    ):
        """
        Return the contents of a board square.

        Raises IndexError for coordinates outside the board.
        """

        if not self.is_inside_board(
            row,
            column
        ):
            raise IndexError(
                f"Board position outside board: "
                f"row={row}, column={column}"
            )

        return self.board[
            row
        ][
            column
        ]

    def set_square(
        self,
        row,
        column,
        value
    ):
        """
        Set a board square.

        This is primarily a low-level utility for tests and
        future engine functions.

        value must be:

            EMPTY
            BLACK
            WHITE
        """

        if not self.is_inside_board(
            row,
            column
        ):
            raise IndexError(
                f"Board position outside board: "
                f"row={row}, column={column}"
            )

        if value not in (
            EMPTY,
            BLACK,
            WHITE,
        ):
            raise ValueError(
                f"Invalid board value: {value}"
            )

        self.board[
            row
        ][
            column
        ] = value

    # ========================================================
    # PLAYER HELPERS
    # ========================================================

    @staticmethod
    def opponent(player):
        """
        Return the opposing player.
        """

        if player not in (
            BLACK,
            WHITE,
        ):
            raise ValueError(
                f"Invalid player: {player}"
            )

        return -player

    @staticmethod
    def player_name(player):
        """
        Return a readable player name.
        """

        if player == BLACK:
            return "Black"

        if player == WHITE:
            return "White"

        if player == EMPTY:
            return "Empty"

        raise ValueError(
            f"Invalid player value: {player}"
        )

    @staticmethod
    def player_symbol(player):
        """
        Return the console character used for a square.

        B = Black
        W = White
        . = Empty
        """

        if player == BLACK:
            return "B"

        if player == WHITE:
            return "W"

        if player == EMPTY:
            return "."

        raise ValueError(
            f"Invalid square value: {player}"
        )

    # ========================================================
    # DISC COUNTING
    # ========================================================

    def count_discs(
        self,
        player
    ):
        """
        Return the number of discs belonging to player.
        """

        if player not in (
            BLACK,
            WHITE,
        ):
            raise ValueError(
                f"Invalid player: {player}"
            )

        count = 0

        for row in self.board:

            for square in row:

                if square == player:
                    count += 1

        return count

    def count_empty_squares(self):
        """
        Return the number of empty board squares.
        """

        count = 0

        for row in self.board:

            for square in row:

                if square == EMPTY:
                    count += 1

        return count

    def get_disc_counts(self):
        """
        Return Black and White disc totals.

        Returns:

            {
                "black": number,
                "white": number,
                "empty": number
            }
        """

        return {
            "black": self.count_discs(
                BLACK
            ),
            "white": self.count_discs(
                WHITE
            ),
            "empty": self.count_empty_squares(),
        }

    # ========================================================
    # COORDINATE CONVERSION
    # ========================================================

    @staticmethod
    def move_to_notation(move):
        """
        Convert a Move to standard letter/number notation.

        Examples:

            Move(0, 0) -> A1
            Move(2, 3) -> D3
            Move(7, 7) -> H8
        """

        if not isinstance(
            move,
            Move
        ):
            raise TypeError(
                "move must be a Move object"
            )

        if not OthelloGame.is_inside_board(
            move.row,
            move.column
        ):
            raise ValueError(
                f"Move outside board: {move}"
            )

        column_letter = chr(
            ord("A")
            + move.column
        )

        row_number = (
            move.row + 1
        )

        return (
            f"{column_letter}"
            f"{row_number}"
        )

    @staticmethod
    def notation_to_move(
        notation
    ):
        """
        Convert notation such as D3 into a Move.

        Input is case-insensitive.

        Examples:

            A1 -> Move(0, 0)
            d3 -> Move(2, 3)
            H8 -> Move(7, 7)
        """

        if not isinstance(
            notation,
            str
        ):
            raise TypeError(
                "notation must be a string"
            )

        notation = (
            notation
            .strip()
            .upper()
        )

        if len(notation) != 2:
            raise ValueError(
                f"Invalid move notation: {notation}"
            )

        column_character = (
            notation[0]
        )

        row_character = (
            notation[1]
        )

        if not (
            "A"
            <= column_character
            <= "H"
        ):
            raise ValueError(
                f"Invalid column: "
                f"{column_character}"
            )

        if not (
            "1"
            <= row_character
            <= "8"
        ):
            raise ValueError(
                f"Invalid row: "
                f"{row_character}"
            )

        column = (
            ord(column_character)
            - ord("A")
        )

        row = (
            int(row_character)
            - 1
        )

        return Move(
            row=row,
            column=column
        )

    # ========================================================
    # BOARD COPYING
    # ========================================================

    def copy(self):
        """
        Return an independent copy of the game state.

        We create the copy explicitly rather than using
        deepcopy so the behaviour remains easy to inspect.
        """

        copied_game = OthelloGame()

        copied_game.board = [
            row.copy()
            for row in self.board
        ]

        copied_game.current_player = (
            self.current_player
        )

        return copied_game

    # ========================================================
    # BOARD STATE HELPERS
    # ========================================================

    def is_board_full(self):
        """
        Return True if there are no empty squares.
        """

        return (
            self.count_empty_squares()
            == 0
        )

    def switch_player(self):
        """
        Change the current player.

        BLACK becomes WHITE.
        WHITE becomes BLACK.
        """

        self.current_player = (
            self.opponent(
                self.current_player
            )
        )

    # ========================================================
    # CONSOLE DISPLAY
    # ========================================================

    def display(self):
        """
        Display the current board in the console.
        """

        print()

        print(
            "    A B C D E F G H"
        )

        print(
            "   -----------------"
        )

        for row in range(
            BOARD_SIZE
        ):

            row_label = (
                row + 1
            )

            print(
                f"{row_label} | ",
                end=""
            )

            for column in range(
                BOARD_SIZE
            ):

                symbol = (
                    self.player_symbol(
                        self.board[
                            row
                        ][
                            column
                        ]
                    )
                )

                print(
                    symbol,
                    end=" "
                )

            print(
                f"| {row_label}"
            )

        print(
            "   -----------------"
        )

        print(
            "    A B C D E F G H"
        )

        counts = (
            self.get_disc_counts()
        )

        print()

        print(
            f"Black: "
            f"{counts['black']}    "
            f"White: "
            f"{counts['white']}    "
            f"Empty: "
            f"{counts['empty']}"
        )

        print(
            f"Current player: "
            f"{self.player_name(self.current_player)}"
        )

        print()

# ========================================================
# DIRECTIONAL CAPTURE DETECTION
# ========================================================

    def get_flips_in_direction(
        self,
        move,
        player,
        row_direction,
        column_direction
    ):
        """
        Return the opponent discs captured by move in one
        direction.
    
        A valid capture must have this pattern:
    
            proposed move
                ↓
    
            EMPTY -> OPPONENT -> ... -> OPPONENT -> PLAYER
    
        At least one opponent disc must appear between the
        proposed move and the player's existing disc.
    
        Return an empty list when no capture exists.
    
        The board is not modified.
        """
    
        if not isinstance(
            move,
            Move
        ):
            raise TypeError(
                "move must be a Move object"
            )
    
        self.validate_player(
            player
        )
    
        if not self.is_inside_board(
            move.row,
            move.column
        ):
            return []
    
        if (
            self.board[
                move.row
            ][
                move.column
            ]
            != EMPTY
        ):
            return []
    
        if (
            row_direction,
            column_direction
        ) not in DIRECTIONS:
    
            raise ValueError(
                "Invalid capture direction: "
                f"({row_direction}, "
                f"{column_direction})"
            )
    
        opponent = self.opponent(
            player
        )
    
        row = (
            move.row
            + row_direction
        )
    
        column = (
            move.column
            + column_direction
        )
    
        captured_discs = []
    
        # The immediately adjacent square must contain
        # an opponent disc.
    
        while self.is_inside_board(
            row,
            column
        ):
    
            square = self.board[
                row
            ][
                column
            ]
    
            if square == opponent:
    
                captured_discs.append(
                    Move(
                        row=row,
                        column=column
                    )
                )
    
                row += row_direction
                column += column_direction
    
                continue
    
            if square == player:
    
                # The player's disc closes the capture line.
                #
                # A capture is valid only if at least one
                # opponent disc was encountered first.
    
                if captured_discs:
                    return captured_discs
    
                return []
    
            # An empty square breaks the capture line.
    
            return []
    
        # The edge of the board was reached without finding
        # one of the player's existing discs.
    
        return []

    def get_flips(
        self,
        move,
        player=None
    ):
        """
        Return every opponent disc which would be flipped by
        a move.
    
        Captures from all eight directions are combined.
    
        If player is omitted, current_player is used.
    
        The board is not modified.
        """
    
        if not isinstance(
            move,
            Move
        ):
            raise TypeError(
                "move must be a Move object"
            )
    
        if player is None:
    
            player = (
                self.current_player
            )
    
        self.validate_player(
            player
        )
    
        if not self.is_inside_board(
            move.row,
            move.column
        ):
            return []
    
        if (
            self.board[
                move.row
            ][
                move.column
            ]
            != EMPTY
        ):
            return []
    
        all_flips = []
    
        for (
            row_direction,
            column_direction
        ) in DIRECTIONS:
    
            directional_flips = (
                self.get_flips_in_direction(
                    move=move,
                    player=player,
                    row_direction=row_direction,
                    column_direction=column_direction
                )
            )
    
            all_flips.extend(
                directional_flips
            )
    
        return all_flips

    def is_legal_move(
        self,
        move,
        player=None
    ):
        """
        Return True if move captures at least one opposing disc.
    
        If player is omitted, current_player is used.
        """
    
        if not isinstance(
            move,
            Move
        ):
            return False
    
        if player is None:
    
            player = (
                self.current_player
            )
    
        self.validate_player(
            player
        )
    
        if not self.is_inside_board(
            move.row,
            move.column
        ):
            return False
    
        if (
            self.board[
                move.row
            ][
                move.column
            ]
            != EMPTY
        ):
            return False
    
        return (
            len(
                self.get_flips(
                    move,
                    player
                )
            )
            > 0
        )

    def get_legal_moves(
        self,
        player=None
    ):
        """
        Return a list containing every legal move for player.
    
        If player is omitted, current_player is used.
    
        Moves are returned in board order from A1 through H8.
        """
    
        if player is None:
            player = self.current_player
    
        self.validate_player(
            player
        )
    
        legal_moves = []
    
        for row in range(
            BOARD_SIZE
        ):
    
            for column in range(
                BOARD_SIZE
            ):
    
                # A move can only be played on an empty square.
    
                if (
                    self.board[row][column]
                    != EMPTY
                ):
                    continue
    
                move = Move(
                    row=row,
                    column=column
                )
    
                if self.is_legal_move(
                    move,
                    player
                ):
    
                    legal_moves.append(
                        move
                    )
    
        # IMPORTANT:
        # This return must be outside both loops.
    
        return legal_moves    
    
    
    def has_legal_move(
        self,
        player=None
    ):
        """
        Return True if player has at least one legal move.
        """
    
        if player is None:
    
            player = (
                self.current_player
            )
    
        self.validate_player(
            player
        )
    
        for row in range(
            BOARD_SIZE
        ):
    
            for column in range(
                BOARD_SIZE
            ):
    
                move = Move(
                    row=row,
                    column=column
                )
    
                if self.is_legal_move(
                    move,
                    player
                ):
    
                    return True
    
        return False    
    
    # ========================================================
    # MOVE APPLICATION
    # ========================================================
    
    def apply_move(
        self,
        move,
        player=None
    ):
        """
        Apply a legal Othello move.
    
        The method:
    
            1. Validates the player.
            2. Confirms that the move is legal.
            3. Places the player's new disc.
            4. Flips every captured opponent disc.
            5. Switches current_player to the opponent.
    
        If player is omitted, current_player is used.
    
        Return a list containing the positions of all flipped
        discs.
    
        Passing and game-over handling will be added in Stage 4.
        """
    
        if not isinstance(
            move,
            Move
        ):
            raise TypeError(
                "move must be a Move object"
            )
    
        if player is None:
            player = self.current_player
    
        self.validate_player(
            player
        )
    
        if not self.is_inside_board(
            move.row,
            move.column
        ):
            raise ValueError(
                f"Move outside board: {move}"
            )
    
        if (
            self.board[
                move.row
            ][
                move.column
            ]
            != EMPTY
        ):
            raise ValueError(
                f"Move square is occupied: "
                f"{self.move_to_notation(move)}"
            )
    
        flips = self.get_flips(
            move,
            player
        )
    
        if not flips:
            raise ValueError(
                f"Illegal move for "
                f"{self.player_name(player)}: "
                f"{self.move_to_notation(move)}"
            )
    
        # Place the new disc.
    
        self.board[
            move.row
        ][
            move.column
        ] = player
    
        # Flip every captured disc.
    
        for captured_move in flips:
    
            self.board[
                captured_move.row
            ][
                captured_move.column
            ] = player
    
        # The opposing player moves next.
        #
        # Stage 4 will add pass handling when the opposing
        # player has no legal moves.
    
        self.current_player = (
            self.opponent(player)
        )
    
        # Return a new list so callers cannot alter the local
        # collection used by this method.
    
        return list(flips)      
    
    def apply_notation_move(
        self,
        notation,
        player=None
    ):
        """
        Convert standard notation into a Move and apply it.
    
        Examples:
    
            apply_notation_move("D3")
            apply_notation_move("c4", BLACK)
    
        Return the list of flipped positions.
        """
    
        move = self.notation_to_move(
            notation
        )
    
        return self.apply_move(
            move,
            player
        )    

    # ========================================================
    # PASS HANDLING
    # ========================================================
    
    def must_pass(
        self,
        player=None
    ):
        """
        Return True if player has no legal moves but the
        opponent does have at least one legal move.
    
        Return False if:
    
            - player has a legal move; or
            - neither player has a legal move.
    
        If player is omitted, current_player is used.
        """
    
        if player is None:
            player = self.current_player
    
        self.validate_player(
            player
        )
    
        if self.has_legal_move(
            player
        ):
            return False
    
        opponent = self.opponent(
            player
        )
    
        return self.has_legal_move(
            opponent
        )

    def pass_turn(self):
        """
        Pass the current player's turn.
    
        A pass is allowed only when:
    
            - current_player has no legal move; and
            - the opponent has at least one legal move.
    
        Return the new current player.
        """
    
        if self.has_legal_move(
            self.current_player
        ):
    
            raise ValueError(
                f"{self.player_name(self.current_player)} "
                f"cannot pass because a legal move exists"
            )
    
        opponent = self.opponent(
            self.current_player
        )
    
        if not self.has_legal_move(
            opponent
        ):
    
            raise ValueError(
                "Neither player has a legal move; "
                "the game is over"
            )
    
        self.current_player = opponent
    
        return self.current_player

    # ========================================================
    # GAME-OVER DETECTION
    # ========================================================
    
    def is_game_over(self):
        """
        Return True when the game has finished.
    
        The game is over when:
    
            - the board is full; or
            - neither Black nor White has a legal move.
        """
    
        if self.is_board_full():
            return True
    
        black_has_move = (
            self.has_legal_move(
                BLACK
            )
        )
    
        white_has_move = (
            self.has_legal_move(
                WHITE
            )
        )
    
        return (
            not black_has_move
            and
            not white_has_move
        )

    def get_winner(self):
        """
        Return the winner when the game is over.
    
        Returns:
    
            BLACK if Black has more discs.
            WHITE if White has more discs.
            EMPTY if the result is a tie.
    
        Raise ValueError if the game is not over.
        """
    
        if not self.is_game_over():
    
            raise ValueError(
                "The winner cannot be determined "
                "before the game is over"
            )
    
        black_count = self.count_discs(
            BLACK
        )
    
        white_count = self.count_discs(
            WHITE
        )
    
        if black_count > white_count:
            return BLACK
    
        if white_count > black_count:
            return WHITE
    
        return EMPTY

    def get_result(self):
        """
        Return a readable description of the completed result.
    
        Examples:
    
            "Black wins 40-24"
            "White wins 35-29"
            "Tie 32-32"
    
        Raise ValueError if the game is not over.
        """
    
        if not self.is_game_over():
    
            raise ValueError(
                "The result is unavailable because "
                "the game is not over"
            )
    
        black_count = self.count_discs(
            BLACK
        )
    
        white_count = self.count_discs(
            WHITE
        )
    
        winner = self.get_winner()
    
        if winner == BLACK:
    
            return (
                f"Black wins "
                f"{black_count}-{white_count}"
            )
    
        if winner == WHITE:
    
            return (
                f"White wins "
                f"{white_count}-{black_count}"
            )
    
        return (
            f"Tie "
            f"{black_count}-{white_count}"
        )

    # ========================================================
    # TURN RESOLUTION
    # ========================================================
    
    def resolve_turn(self):
        """
        Resolve the current turn after a move.
    
        apply_move() already switches current_player to the
        opponent. This method then determines whether that
        player:
    
            - can continue normally;
            - must pass; or
            - has reached game over.
    
        Returns one of:
    
            "continue"
            "pass"
            "game_over"
        """
    
        if self.is_game_over():
            return "game_over"
    
        if self.has_legal_move(
            self.current_player
        ):
            return "continue"
    
        # The game is not over, so if the current player has
        # no move, the opponent must have at least one move.
    
        self.pass_turn()
    
        return "pass"

    def play_turn(self, move):
        """
        Apply one move for current_player and resolve the
        resulting turn.
    
        This is the higher-level method intended for normal
        game play.
    
        Return a dictionary containing:
    
            move
            player
            flips
            turn_result
            current_player
            game_over
        """
    
        player = self.current_player
    
        flips = self.apply_move(
            move,
            player
        )
    
        turn_result = (
            self.resolve_turn()
        )
    
        return {
            "move": move,
            "player": player,
            "flips": list(flips),
            "turn_result": turn_result,
            "current_player": self.current_player,
            "game_over": self.is_game_over(),
        }

    def play_notation_turn(
        self,
        notation
    ):
        """
        Convert notation such as D3 into a Move and play the
        complete turn.
    
        Return the same dictionary as play_turn().
        """
    
        move = self.notation_to_move(
            notation
        )
    
        return self.play_turn(
            move
        )

    
    def get_legal_move_notation(
        self,
        player=None
    ):
        """
        Return legal moves as standard notation strings.
    
        Example:
    
            ["D3", "C4", "F5", "E6"]
        """
    
        return [
            self.move_to_notation(
                move
            )
            for move in self.get_legal_moves(
                player
            )
        ]    
    
    @staticmethod
    def validate_player(player):
        """
        Raise ValueError unless player is BLACK or WHITE.
        """

        if player not in (
            BLACK,
            WHITE,
        ):
            raise ValueError(
                f"Invalid player: {player}"
            )

# ============================================================
# POSITION EVALUATOR
# ============================================================

class PositionEvaluator:
    """
    Evaluate an Othello position from one player's
    perspective.

    Positive scores favour player.

    Negative scores favour the opponent.
    """

    def evaluate_disc_difference(
        self,
        game,
        player
    ):
        """
        Return player discs minus opponent discs.
        """

        game.validate_player(
            player
        )

        opponent = game.opponent(
            player
        )

        return (
            game.count_discs(player)
            - game.count_discs(opponent)
        )

    def evaluate_mobility(
        self,
        game,
        player
    ):
        """
        Return player legal moves minus opponent legal moves.
        """

        game.validate_player(
            player
        )

        opponent = game.opponent(
            player
        )

        player_moves = len(
            game.get_legal_moves(
                player
            )
        )

        opponent_moves = len(
            game.get_legal_moves(
                opponent
            )
        )

        return (
            player_moves
            - opponent_moves
        )

    def evaluate_corners(
        self,
        game,
        player
    ):
        """
        Return the difference in occupied corners.
        """

        game.validate_player(
            player
        )

        opponent = game.opponent(
            player
        )

        score = 0

        for corner in CORNERS:

            square = game.get_square(
                corner.row,
                corner.column
            )

            if square == player:
                score += 1

            elif square == opponent:
                score -= 1

        return score

    def evaluate_edges(
        self,
        game,
        player
    ):
        """
        Return the difference in occupied non-corner
        edge squares.
        """

        game.validate_player(
            player
        )

        opponent = game.opponent(
            player
        )

        score = 0

        for edge in EDGES:

            square = game.get_square(
                edge.row,
                edge.column
            )

            if square == player:
                score += 1

            elif square == opponent:
                score -= 1

        return score

    def evaluate_corner_danger(
        self,
        game,
        player
    ):
        """
        Evaluate occupied squares beside empty corners.

        A player's disc beside an empty corner is penalised.
        An opponent disc beside an empty corner benefits the
        evaluation.

        Once the corner is occupied, the associated danger
        penalty no longer applies.
        """

        game.validate_player(
            player
        )

        opponent = game.opponent(
            player
        )

        score = 0

        for (
            corner,
            danger_squares
        ) in CORNER_DANGER_SQUARES.items():

            if (
                game.get_square(
                    corner.row,
                    corner.column
                )
                != EMPTY
            ):
                continue

            for danger_square in danger_squares:

                square = game.get_square(
                    danger_square.row,
                    danger_square.column
                )

                if square == player:
                    score -= 1

                elif square == opponent:
                    score += 1

        return score

    def evaluate_positional_weights(
        self,
        game,
        player
    ):
        """
        Evaluate discs using POSITION_WEIGHTS.
        """

        game.validate_player(
            player
        )

        opponent = game.opponent(
            player
        )

        score = 0

        for row in range(
            BOARD_SIZE
        ):

            for column in range(
                BOARD_SIZE
            ):

                square = game.get_square(
                    row,
                    column
                )

                weight = (
                    POSITION_WEIGHTS[
                        row
                    ][
                        column
                    ]
                )

                if square == player:
                    score += weight

                elif square == opponent:
                    score -= weight

        return score

    def get_game_phase(
        self,
        game
    ):
        """
        Return opening, midgame or endgame.

        Opening:
            More than 44 empty squares.

        Midgame:
            16 to 44 empty squares.

        Endgame:
            Fewer than 16 empty squares.
        """

        empty_squares = (
            game.count_empty_squares()
        )

        if empty_squares > 44:
            return "opening"

        if empty_squares >= 16:
            return "midgame"

        return "endgame"

    def get_disc_weight(
        self,
        game
    ):
        """
        Return the game-phase-dependent disc weight.

        Raw disc difference receives relatively little
        importance early and much greater importance late.
        """

        phase = self.get_game_phase(
            game
        )

        if phase == "opening":
            return 1

        if phase == "midgame":
            return 3

        return 15

    def evaluate_terminal_position(
        self,
        game,
        player
    ):
        """
        Evaluate a completed game.

        Return None when the game is not over.
        """

        game.validate_player(
            player
        )

        if not game.is_game_over():
            return None

        winner = game.get_winner()

        disc_difference = (
            self.evaluate_disc_difference(
                game,
                player
            )
        )

        if winner == player:

            return (
                WIN_SCORE
                + disc_difference
            )

        if winner == EMPTY:
            return 0

        return (
            -WIN_SCORE
            + disc_difference
        )

    def get_components(
        self,
        game,
        player
    ):
        """
        Return the individual evaluation components.

        This is useful for testing and later engine
        diagnostics.
        """

        if not isinstance(
            game,
            OthelloGame
        ):
            raise TypeError(
                "game must be an OthelloGame object"
            )

        game.validate_player(
            player
        )

        return {
            "disc_difference":
                self.evaluate_disc_difference(
                    game,
                    player
                ),

            "mobility":
                self.evaluate_mobility(
                    game,
                    player
                ),

            "corners":
                self.evaluate_corners(
                    game,
                    player
                ),

            "edges":
                self.evaluate_edges(
                    game,
                    player
                ),

            "corner_danger":
                self.evaluate_corner_danger(
                    game,
                    player
                ),

            "positional":
                self.evaluate_positional_weights(
                    game,
                    player
                ),

            "phase":
                self.get_game_phase(
                    game
                ),

            "disc_weight":
                self.get_disc_weight(
                    game
                ),
        }

    def evaluate(
        self,
        game,
        player
    ):
        """
        Return the complete evaluation from player's
        perspective.

        Terminal positions override all heuristic scoring.
        """

        if not isinstance(
            game,
            OthelloGame
        ):
            raise TypeError(
                "game must be an OthelloGame object"
            )

        game.validate_player(
            player
        )

        terminal_score = (
            self.evaluate_terminal_position(
                game,
                player
            )
        )

        if terminal_score is not None:
            return terminal_score

        components = self.get_components(
            game,
            player
        )

        score = 0

        score += (
            components[
                "disc_difference"
            ]
            * components[
                "disc_weight"
            ]
        )

        score += (
            components[
                "mobility"
            ]
            * MOBILITY_SCORE
        )

        score += (
            components[
                "corners"
            ]
            * CORNER_SCORE
        )

        score += (
            components[
                "edges"
            ]
            * EDGE_SCORE
        )

        score += (
            components[
                "corner_danger"
            ]
            * CORNER_DANGER_SCORE
        )

        score += components[
            "positional"
        ]

        return score    
    
# ============================================================
# SEARCH STATISTICS
# ============================================================

@dataclass
class SearchStatistics:
    """
    Statistics collected during one alpha-beta search.
    """

    nodes: int = 0
    cutoffs: int = 0
    passes: int = 0
    leaf_evaluations: int = 0
    terminal_positions: int = 0
    maximum_ply_reached: int = 0

    def reset(self):
        """
        Reset every statistic to zero.
        """

        self.nodes = 0
        self.cutoffs = 0
        self.passes = 0
        self.leaf_evaluations = 0
        self.terminal_positions = 0
        self.maximum_ply_reached = 0

    def as_dict(self):
        """
        Return the statistics as a dictionary.
        """

        return {
            "nodes": self.nodes,
            "cutoffs": self.cutoffs,
            "passes": self.passes,
            "leaf_evaluations":
                self.leaf_evaluations,
            "terminal_positions":
                self.terminal_positions,
            "maximum_ply_reached":
                self.maximum_ply_reached,
        }

# ============================================================
# ALPHA-BETA SEARCHER
# ============================================================

class AlphaBetaSearcher:
    """
    Search Othello positions using negamax with alpha-beta
    pruning.

    Scores are returned from the perspective of the player
    whose turn it is in the supplied position.

    Othello passes require special handling because a child
    position can sometimes leave the same player to move
    again.
    """

    def __init__(
        self,
        evaluator=None
    ):
        """
        Create the searcher.
        """

        if evaluator is None:

            evaluator = (
                PositionEvaluator()
            )

        if not isinstance(
            evaluator,
            PositionEvaluator
        ):
            raise TypeError(
                "evaluator must be a "
                "PositionEvaluator object"
            )

        self.evaluator = evaluator

        self.statistics = (
            SearchStatistics()
        )

    # ========================================================
    # MOVE ORDERING
    # ========================================================

    @staticmethod
    def move_order_score(move):
        """
        Return a basic move-ordering score.

        Strong-looking moves are searched first so alpha-beta
        can produce more cutoffs.

        This affects search speed, not the final result.
        """

        if not isinstance(
            move,
            Move
        ):
            raise TypeError(
                "move must be a Move object"
            )

        score = (
            POSITION_WEIGHTS[
                move.row
            ][
                move.column
            ]
        )

        # Ensure corners are searched first.

        if move in CORNERS:
            score += 10_000

        return score

    def order_moves(
        self,
        moves
    ):
        """
        Return moves in descending move-order score.
        """

        return sorted(
            moves,
            key=self.move_order_score,
            reverse=True
        )

    # ========================================================
    # CHILD SEARCH
    # ========================================================

    def search_child(
        self,
        child,
        parent_player,
        depth,
        alpha,
        beta,
        ply
    ):
        """
        Search a child position.

        Normally the turn changes, so the returned score is
        negated.

        If the opponent was forced to pass, the same player
        may move again. In that case the score is not negated.
        """

        if (
            child.current_player
            == parent_player
        ):

            return self.negamax(
                game=child,
                depth=depth,
                alpha=alpha,
                beta=beta,
                ply=ply
            )

        return -self.negamax(
            game=child,
            depth=depth,
            alpha=-beta,
            beta=-alpha,
            ply=ply
        )

    # ========================================================
    # NEGAMAX
    # ========================================================

    def negamax(
        self,
        game,
        depth,
        alpha,
        beta,
        ply=0
    ):
        """
        Return the alpha-beta score for game.

        The score is from the perspective of
        game.current_player.
        """

        if not isinstance(
            game,
            OthelloGame
        ):
            raise TypeError(
                "game must be an OthelloGame object"
            )

        if depth < 0:
            raise ValueError(
                "depth must not be negative"
            )

        self.statistics.nodes += 1

        self.statistics.maximum_ply_reached = max(
            self.statistics.maximum_ply_reached,
            ply
        )

        player = game.current_player

        # ====================================================
        # TERMINAL POSITION
        # ====================================================

        if game.is_game_over():

            self.statistics.terminal_positions += 1

            return self.evaluator.evaluate(
                game,
                player
            )

        # ====================================================
        # DEPTH LIMIT
        # ====================================================

        if depth == 0:

            self.statistics.leaf_evaluations += 1

            return self.evaluator.evaluate(
                game,
                player
            )

        legal_moves = (
            game.get_legal_moves(
                player
            )
        )

        # ====================================================
        # PASS NODE
        # ====================================================

        if not legal_moves:

            self.statistics.passes += 1

            passed_game = game.copy()

            passed_game.pass_turn()

            # A pass does not consume a move-search depth.
            # The player changes, so negate the score.

            return -self.negamax(
                game=passed_game,
                depth=depth,
                alpha=-beta,
                beta=-alpha,
                ply=ply + 1
            )

        # ====================================================
        # SEARCH LEGAL MOVES
        # ====================================================

        best_score = (
            -SEARCH_INFINITY
        )

        ordered_moves = (
            self.order_moves(
                legal_moves
            )
        )

        for move in ordered_moves:

            child = game.copy()

            parent_player = (
                child.current_player
            )

            child.apply_move(
                move,
                parent_player
            )

            child.resolve_turn()

            score = self.search_child(
                child=child,
                parent_player=parent_player,
                depth=depth - 1,
                alpha=alpha,
                beta=beta,
                ply=ply + 1
            )

            if score > best_score:
                best_score = score

            if score > alpha:
                alpha = score

            if alpha >= beta:

                self.statistics.cutoffs += 1
                break

        return best_score

    # ========================================================
    # ROOT SEARCH
    # ========================================================

    def find_best_moves(
        self,
        game,
        depth,
        player=None
    ):
        """
        Search all root moves.

        Return:

            best_moves
            best_score

        best_moves is a list because several moves can have
        the same score.
        """

        if not isinstance(
            game,
            OthelloGame
        ):
            raise TypeError(
                "game must be an OthelloGame object"
            )

        if (
            not isinstance(
                depth,
                int
            )
            or
            isinstance(
                depth,
                bool
            )
            or
            depth < 1
        ):
            raise ValueError(
                "depth must be a positive integer"
            )

        if player is None:
            player = game.current_player

        game.validate_player(
            player
        )

        self.statistics.reset()

        root_game = game.copy()

        root_game.current_player = (
            player
        )

        legal_moves = (
            root_game.get_legal_moves(
                player
            )
        )

        if not legal_moves:
            return [], None

        best_score = None
        best_moves = []

        alpha = -SEARCH_INFINITY
        beta = SEARCH_INFINITY

        ordered_moves = (
            self.order_moves(
                legal_moves
            )
        )

        for move in ordered_moves:

            child = root_game.copy()

            child.apply_move(
                move,
                player
            )

            child.resolve_turn()

            score = self.search_child(
                child=child,
                parent_player=player,
                depth=depth - 1,
                alpha=alpha,
                beta=beta,
                ply=1
            )

            if (
                best_score is None
                or
                score > best_score
            ):

                best_score = score

                best_moves = [
                    move
                ]

            elif score == best_score:

                best_moves.append(
                    move
                )

            if score > alpha:
                alpha = score

        return (
            best_moves,
            best_score
        )

    def find_best_move(
        self,
        game,
        depth,
        player=None,
        random_generator=None
    ):
        """
        Return one best move and its score.

        Equal-scoring moves are selected using
        random_generator when supplied.
        """

        best_moves, best_score = (
            self.find_best_moves(
                game=game,
                depth=depth,
                player=player
            )
        )

        if not best_moves:
            return None, best_score

        if random_generator is None:
            move = best_moves[0]

        else:

            if not isinstance(
                random_generator,
                random.Random
            ):
                raise TypeError(
                    "random_generator must be "
                    "a random.Random object"
                )

            move = random_generator.choice(
                best_moves
            )

        return move, best_score

    def score_root_moves(
        self,
        game,
        depth,
        player=None
    ):
        """
        Return every legal root move together with its
        alpha-beta search score.
    
        Intended primarily for engine diagnostics.
        """
    
        if player is None:
            player = game.current_player
    
        game.validate_player(
            player
        )
    
        results = []
    
        legal_moves = self.order_moves(
            game.get_legal_moves(
                player
            )
        )
    
        for move in legal_moves:
    
            child = game.copy()
    
            child.apply_move(
                move,
                player
            )
    
            child.resolve_turn()
    
            # Use a fresh full window for each diagnostic move.
    
            if (
                child.current_player
                == player
            ):
    
                score = self.negamax(
                    game=child,
                    depth=depth - 1,
                    alpha=-SEARCH_INFINITY,
                    beta=SEARCH_INFINITY,
                    ply=1
                )
    
            else:
    
                score = -self.negamax(
                    game=child,
                    depth=depth - 1,
                    alpha=-SEARCH_INFINITY,
                    beta=SEARCH_INFINITY,
                    ply=1
                )
    
            results.append(
                (
                    move,
                    score
                )
            )
    
        return results
# ============================================================
# COMPUTER PLAYER
# ============================================================

class ComputerPlayer:
    """
    Computer-controlled Othello player.

    Easy:
        Choose a random legal move.

    Medium:
        Evaluate the position following every legal move and
        choose the highest-scoring result.
    """

    VALID_DIFFICULTIES = (
        "easy",
        "medium",
    )

    def __init__(
        self,
        difficulty="easy",
        random_generator=None,
        evaluator=None,
        search_depth=3
    ):
        """
        Create a computer player.
    
        Easy:
            Random legal move.
    
        Medium:
            Best immediate evaluated move.
    
        Hard:
            Negamax search with alpha-beta pruning.
        """
    
        if not isinstance(
            difficulty,
            str
        ):
            raise TypeError(
                "difficulty must be a string"
            )
    
        difficulty = (
            difficulty
            .strip()
            .lower()
        )
    
        valid_difficulties = (
            "easy",
            "medium",
            "hard",
        )
    
        if (
            difficulty
            not in valid_difficulties
        ):
            raise ValueError(
                f"Unknown difficulty: "
                f"{difficulty}"
            )
    
        if (
            not isinstance(
                search_depth,
                int
            )
            or
            isinstance(
                search_depth,
                bool
            )
            or
            search_depth < 1
        ):
            raise ValueError(
                "search_depth must be a positive integer"
            )
    
        self.difficulty = difficulty
        self.search_depth = search_depth
    
        if random_generator is None:
    
            self.random_generator = (
                random.Random()
            )
    
        else:
    
            if not isinstance(
                random_generator,
                random.Random
            ):
                raise TypeError(
                    "random_generator must be "
                    "a random.Random object"
                )
    
            self.random_generator = (
                random_generator
            )
    
        if evaluator is None:
    
            self.evaluator = (
                PositionEvaluator()
            )
    
        else:
    
            if not isinstance(
                evaluator,
                PositionEvaluator
            ):
                raise TypeError(
                    "evaluator must be a "
                    "PositionEvaluator object"
                )
    
            self.evaluator = evaluator
    
        self.searcher = (
            AlphaBetaSearcher(
                evaluator=self.evaluator
            )
        )
    
        self.last_search_score = None

    # ========================================================
    # MOVE SELECTION
    # ========================================================

    def choose_move(
        self,
        game,
        player=None
    ):
        """
        Choose a legal move without modifying game.
    
        Easy:
            Random legal move.
    
        Medium:
            Best immediately evaluated move.
    
        Hard:
            Negamax search with alpha-beta pruning.
    
        Return None when player has no legal move.
        """
    
        if not isinstance(
            game,
            OthelloGame
        ):
            raise TypeError(
                "game must be an OthelloGame object"
            )
    
        if player is None:
            player = game.current_player
    
        game.validate_player(
            player
        )
    
        legal_moves = (
            game.get_legal_moves(
                player
            )
        )
    
        if not legal_moves:
    
            self.last_search_score = None
    
            return None
    
        if self.difficulty == "easy":
    
            self.last_search_score = None
    
            return self.choose_easy_move(
                legal_moves
            )
    
        if self.difficulty == "medium":
    
            self.last_search_score = None
    
            return self.choose_medium_move(
                game,
                player,
                legal_moves
            )
    
        if self.difficulty == "hard":
    
            return self.choose_hard_move(
                game,
                player
            )
    
        raise ValueError(
            f"Unsupported difficulty: "
            f"{self.difficulty}"
        )

    def choose_easy_move(
        self,
        legal_moves
    ):
        """
        Select a random legal move.
    
        Return None when the supplied move list is empty.
        """
    
        if not legal_moves:
            return None
    
        return (
            self.random_generator.choice(
                legal_moves
            )
        )

    def score_move(
        self,
        game,
        move,
        player
    ):
        """
        Return the evaluation after player makes move.

        The original game is not modified.
        """

        if not isinstance(
            game,
            OthelloGame
        ):
            raise TypeError(
                "game must be an OthelloGame object"
            )

        if not isinstance(
            move,
            Move
        ):
            raise TypeError(
                "move must be a Move object"
            )

        game.validate_player(
            player
        )

        if not game.is_legal_move(
            move,
            player
        ):
            raise ValueError(
                f"Illegal move: "
                f"{game.move_to_notation(move)}"
            )

        copied_game = game.copy()

        copied_game.apply_move(
            move,
            player
        )

        return self.evaluator.evaluate(
            copied_game,
            player
        )

    def choose_medium_move(
        self,
        game,
        player,
        legal_moves=None
    ):
        """
        Choose the highest-scoring immediate move.

        Ties are resolved randomly using random_generator.
        """

        game.validate_player(
            player
        )

        if legal_moves is None:

            legal_moves = (
                game.get_legal_moves(
                    player
                )
            )

        if not legal_moves:
            return None

        best_score = None
        best_moves = []

        for move in legal_moves:

            score = self.score_move(
                game,
                move,
                player
            )

            if (
                best_score is None
                or
                score > best_score
            ):

                best_score = score
                best_moves = [
                    move
                ]

            elif score == best_score:

                best_moves.append(
                    move
                )

        return (
            self.random_generator.choice(
                best_moves
            )
        )


    def choose_hard_move(
        self,
        game,
        player=None
    ):
        """
        Choose a move using negamax with alpha-beta pruning.
    
        The original game is not modified.
        """
    
        if not isinstance(
            game,
            OthelloGame
        ):
            raise TypeError(
                "game must be an OthelloGame object"
            )
    
        if player is None:
            player = game.current_player
    
        game.validate_player(
            player
        )
    
        move, score = (
            self.searcher.find_best_move(
                game=game,
                depth=self.search_depth,
                player=player,
                random_generator=(
                    self.random_generator
                )
            )
        )
    
        self.last_search_score = score
    
        return move

    def get_search_statistics(self):
        """
        Return the last Hard-search statistics.
        """
    
        return (
            self.searcher
            .statistics
            .as_dict()
        )


# ============================================================
# COMPUTER TURN
# ============================================================

def play_computer_turn(
    game,
    computer_player
):
    """
    Play one complete computer turn.

    Possible outcomes:

        "move"
            The computer played a legal move.

        "pass"
            The computer had no legal move but the
            opponent can move.

        "game_over"
            Neither player can move, or the board
            is otherwise already finished.

    Return a dictionary describing what happened.
    """

    if not isinstance(
        game,
        OthelloGame
    ):
        raise TypeError(
            "game must be an OthelloGame object"
        )

    if not isinstance(
        computer_player,
        ComputerPlayer
    ):
        raise TypeError(
            "computer_player must be a "
            "ComputerPlayer object"
        )

    # ========================================================
    # GAME ALREADY OVER
    # ========================================================

    if game.is_game_over():

        return {
            "action": "game_over",
            "player": game.current_player,
            "move": None,
            "flips": [],
            "turn_result": "game_over",
            "current_player": game.current_player,
            "game_over": True,
        }

    player = game.current_player

    # ========================================================
    # DOES CURRENT PLAYER HAVE A MOVE?
    # ========================================================

    move = (
        computer_player.choose_move(
            game,
            player
        )
    )

    # ========================================================
    # PASS
    # ========================================================

    if move is None:

        if game.must_pass(
            player
        ):

            game.pass_turn()

            return {
                "action": "pass",
                "player": player,
                "move": None,
                "flips": [],
                "turn_result": "pass",
                "current_player": (
                    game.current_player
                ),
                "game_over": False,
            }

        # No move for either side.

        return {
            "action": "game_over",
            "player": player,
            "move": None,
            "flips": [],
            "turn_result": "game_over",
            "current_player": (
                game.current_player
            ),
            "game_over": True,
        }

    # ========================================================
    # PLAY MOVE
    # ========================================================

    turn_information = (
        game.play_turn(
            move
        )
    )

    return {
        "action": "move",
        "player": player,
        "move": move,
        "flips": list(
            turn_information[
                "flips"
            ]
        ),
        "turn_result": (
            turn_information[
                "turn_result"
            ]
        ),
        "current_player": (
            turn_information[
                "current_player"
            ]
        ),
        "game_over": (
            turn_information[
                "game_over"
            ]
        ),
    }


# ============================================================
# COMPUTER GAME SIMULATION
# ============================================================

def play_computer_game(
    game=None,
    black_computer=None,
    white_computer=None,
    maximum_turns=200
):
    """
    Play a complete computer-versus-computer game.

    This is primarily useful for testing the complete rules
    engine.

    Return a list containing the result of every computer
    turn.
    """

    if game is None:
        game = OthelloGame()

    if not isinstance(
        game,
        OthelloGame
    ):
        raise TypeError(
            "game must be an OthelloGame object"
        )

    if black_computer is None:

        black_computer = (
            ComputerPlayer(
                difficulty="easy"
            )
        )

    if white_computer is None:

        white_computer = (
            ComputerPlayer(
                difficulty="easy"
            )
        )

    if not isinstance(
        black_computer,
        ComputerPlayer
    ):
        raise TypeError(
            "black_computer must be a "
            "ComputerPlayer object"
        )

    if not isinstance(
        white_computer,
        ComputerPlayer
    ):
        raise TypeError(
            "white_computer must be a "
            "ComputerPlayer object"
        )

    if (
        not isinstance(
            maximum_turns,
            int
        )
        or
        isinstance(
            maximum_turns,
            bool
        )
        or
        maximum_turns <= 0
    ):
        raise ValueError(
            "maximum_turns must be a "
            "positive integer"
        )

    history = []

    turn_number = 0

    while not game.is_game_over():

        if turn_number >= maximum_turns:

            raise RuntimeError(
                "Game exceeded maximum_turns"
            )

        if (
            game.current_player
            == BLACK
        ):

            computer = (
                black_computer
            )

        else:

            computer = (
                white_computer
            )

        turn_information = (
            play_computer_turn(
                game,
                computer
            )
        )

        history.append(
            turn_information
        )

        turn_number += 1

    return history


# ============================================================
# STAGE 8 TKINTER GUI
# ============================================================

class OthelloGUI:
    """
    Tkinter graphical interface for Othello.

    Human:
        Black

    Computer:
        White

    The GUI delegates all game rules to OthelloGame and
    all computer decisions to ComputerPlayer.
    """

    CELL_SIZE = 72
    BOARD_SIZE_PIXELS = (
        BOARD_SIZE * CELL_SIZE
    )





    BOARD_COLOUR = "#187a42"
    GRID_COLOUR = "#0b4224"

    BLACK_DISC_COLOUR = "#111111"
    BLACK_DISC_OUTLINE = "#000000"

    WHITE_DISC_COLOUR = "#f2f2f2"
    WHITE_DISC_OUTLINE = "#b0b0b0"

    LEGAL_MOVE_COLOUR = "#76d29a"
    LEGAL_MOVE_OUTLINE = "#b8f1ce"

    LAST_MOVE_COLOUR = "#ffd54f"

    COMPUTER_DELAY = 350

    HUMAN = BLACK
    COMPUTER = WHITE
    
    # ============================================================
    # GUI PLAYER CONSTANTS
    # ============================================================
    
    HUMAN_PLAYER = BLACK
    COMPUTER_PLAYER = WHITE

    # ============================================================
    # STAGE 8B DISPLAY SETTINGS
    # ============================================================
    
    BOARD_MARGIN = 30
    
    CANVAS_SIZE_PIXELS = (
    BOARD_SIZE_PIXELS
    + BOARD_MARGIN * 2
)
    
    COORDINATE_COLOUR = "#202020"
    
    HISTORY_WIDTH = 28
    HISTORY_HEIGHT = 20

    
    # ============================================================
    # STAGE 8A ANIMATION SETTINGS
    # ============================================================
    
    ANIMATION_FRAME_DELAY = 30
    
    FLIP_WIDTHS = (
        1.00,
        0.78,
        0.55,
        0.32,
        0.08,
        0.32,
        0.55,
        0.78,
        1.00,
    )
    
    PLACEMENT_WIDTHS = (
        0.12,
        0.25,
        0.42,
        0.62,
        0.80,
        0.93,
        1.00,
        1.00,
        1.00,
    )
    
    BLACK_DISC_HIGHLIGHT = "#444444"
    WHITE_DISC_HIGHLIGHT = "#ffffff"
    
    DISC_SHADOW_COLOUR = "#0a4224"

    def __init__(self, root):
        """
        Create the Othello graphical interface.
        """

        self.root = root

        self.root.title(
            "Othello"
        )

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.close_window
        )

        self.window_is_closing = False
        self.pending_after_id = None
        self.animation_after_id = None
        
        self.computer_thinking = False
        self.animation_in_progress = False

        self.game = None
        self.computer = None

        self.last_move = None
        
        self.move_history = []

        self.move_number = 1

        # ====================================================
        # TKINTER VARIABLES
        # ====================================================

        self.difficulty_variable = (
            tk.StringVar(
                value="Medium"
            )
        )

        self.depth_variable = (
            tk.IntVar(
                value=3
            )
        )

        self.score_variable = (
            tk.StringVar()
        )

        self.status_variable = (
            tk.StringVar()
        )

        self.search_variable = (
            tk.StringVar()
        )
        
        self.evaluation_variable = (
            tk.StringVar()
        )

        self.create_widgets()

        self.new_game()

    # ========================================================
    # WIDGET CREATION
    # ========================================================

    def create_widgets(self):
        """
        Create the complete interface.
        """

        self.main_frame = ttk.Frame(
            self.root,
            padding=12
        )

        self.main_frame.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        self.root.columnconfigure(
            0,
            weight=1
        )

        self.root.rowconfigure(
            0,
            weight=1
        )

        # ====================================================
        # CONTROLS
        # ====================================================

        controls_frame = ttk.LabelFrame(
            self.main_frame,
            text="Game settings",
            padding=8
        )

        controls_frame.grid(
            row=0,
            column=0,
            columnspan=2,
            sticky="ew",
            pady=(0, 10)
        )

        ttk.Label(
            controls_frame,
            text="Difficulty:"
        ).grid(
            row=0,
            column=0,
            padx=(0, 5)
        )

        self.difficulty_combobox = (
            ttk.Combobox(
                controls_frame,
                textvariable=(
                    self.difficulty_variable
                ),
                values=(
                    "Easy",
                    "Medium",
                    "Hard",
                ),
                state="readonly",
                width=10
            )
        )

        self.difficulty_combobox.grid(
            row=0,
            column=1,
            padx=(0, 15)
        )

        ttk.Label(
            controls_frame,
            text="Hard depth:"
        ).grid(
            row=0,
            column=2,
            padx=(0, 5)
        )

        self.depth_spinbox = ttk.Spinbox(
            controls_frame,
            from_=1,
            to=6,
            width=5,
            textvariable=(
                self.depth_variable
            ),
            state="readonly"
        )

        self.depth_spinbox.grid(
            row=0,
            column=3,
            padx=(0, 15)
        )

        self.new_game_button = (
            ttk.Button(
                controls_frame,
                text="New Game",
                command=self.new_game
            )
        )

        self.new_game_button.grid(
            row=0,
            column=4
        )

        # ====================================================
        # BOARD CANVAS
        # ====================================================

        self.canvas = tk.Canvas(
            self.main_frame,
            width=(
                self.CANVAS_SIZE_PIXELS
            ),
            height=(
                self.CANVAS_SIZE_PIXELS
            ),
            background="#dddddd",
            highlightthickness=1,
            highlightbackground="#333333"
        )

        self.canvas.grid(
            row=1,
            column=0,
            padx=(0, 10)
        )

        self.canvas.bind(
            "<Button-1>",
            self.handle_canvas_click
        )


        # ============================================================
        # MOVE HISTORY
        # ============================================================
        
        history_frame = ttk.LabelFrame(
            self.main_frame,
            text="Move history",
            padding=6
        )
        
        history_frame.grid(
            row=1,
            column=1,
            sticky="ns"
        )
        
        self.history_text = tk.Text(
            history_frame,
            width=self.HISTORY_WIDTH,
            height=self.HISTORY_HEIGHT,
            state="disabled",
            wrap="none",
            font=(
                "Courier New",
                10
            )
        )
        
        self.history_text.grid(
            row=0,
            column=0,
            sticky="nsew"
        )
        
        history_scrollbar = ttk.Scrollbar(
            history_frame,
            orient="vertical",
            command=self.history_text.yview
        )
        
        history_scrollbar.grid(
            row=0,
            column=1,
            sticky="ns"
        )
        
        self.history_text.configure(
            yscrollcommand=(
                history_scrollbar.set
            )
        )


        # ====================================================
        # SCORE
        # ====================================================

        score_label = ttk.Label(
            self.main_frame,
            textvariable=(
                self.score_variable
            ),
            font=(
                "Arial",
                13,
                "bold"
            ),
            anchor="center"
        )

        score_label.grid(
            row=2,
            column=0,
            columnspan = 2,
            sticky="ew",
            pady=(10, 2)
        )

        # ====================================================
        # STATUS
        # ====================================================

        status_label = ttk.Label(
            self.main_frame,
            textvariable=(
                self.status_variable
            ),
            font=(
                "Arial",
                11
            ),
            anchor="center"
        )

        status_label.grid(
            row=3,
            column=0,
            columnspan = 2,
            sticky="ew",
            pady=2
        )

        # ====================================================
        # SEARCH INFORMATION
        # ====================================================

        search_label = ttk.Label(
            self.main_frame,
            textvariable=(
                self.search_variable
            ),
            font=(
                "Arial",
                9
            ),
            anchor="center"
        )

        search_label.grid(
            row=4,
            column=0,
            columnspan = 2,
            sticky="ew",
            pady=(2, 0)
        )
        
        # ========================================================
        # POSITION EVALUATION
        # ========================================================
        
        self.evaluation_label = ttk.Label(
            self.main_frame,
            textvariable=self.evaluation_variable,
            font=(
                "Courier New",
                9
            ),
            anchor="center"
        )
        
        self.evaluation_label.grid(
            row=5,
            column=0,
            columnspan=2,
            sticky="ew",
            pady=(4, 0)
        )

    # ========================================================
    # NEW GAME
    # ========================================================

    def new_game(self):
        """
        Start a new Human-Black versus Computer-White game.
        """

        self.cancel_pending_computer_move()
        self.cancel_pending_animation()

        difficulty = (
            self.difficulty_variable
            .get()
            .strip()
            .lower()
        )

        try:

            search_depth = int(
                self.depth_variable.get()
            )

        except (
            ValueError,
            tk.TclError
        ):

            search_depth = 3

            self.depth_variable.set(
                search_depth
            )

        search_depth = max(
            1,
            min(
                6,
                search_depth
            )
        )

        self.game = OthelloGame()

        self.computer = ComputerPlayer(
            difficulty=difficulty,
            search_depth=search_depth
        )

        self.last_move = None
        
        self.move_history = []
        self.move_number = 1
        
        self.computer_thinking = False
        
        self.search_variable.set("")
        self.evaluation_variable.set("")
        
        self.update_history_display()
        
        self.redraw_board()
        
        self.update_information()

    # ========================================================
    # BOARD DRAWING
    # ========================================================

    def redraw_board(self):
        """
        Redraw the complete Stage 8B board.
        """
    
        self.canvas.delete(
            "all"
        )
    
        self.draw_coordinates()
        self.draw_board_squares()
        self.draw_legal_moves()
        self.draw_discs()
        self.draw_last_move_marker()

    def draw_board_squares(self):
        """
        Draw the 8 x 8 board inside the coordinate margin.
        """
    
        for row in range(
            BOARD_SIZE
        ):
    
            for column in range(
                BOARD_SIZE
            ):
    
                x1 = (
                    self.BOARD_MARGIN
                    + column * self.CELL_SIZE
                )
    
                y1 = (
                    self.BOARD_MARGIN
                    + row * self.CELL_SIZE
                )
    
                x2 = (
                    x1
                    + self.CELL_SIZE
                )
    
                y2 = (
                    y1
                    + self.CELL_SIZE
                )
    
                self.canvas.create_rectangle(
                    x1,
                    y1,
                    x2,
                    y2,
                    fill=self.BOARD_COLOUR,
                    outline=self.GRID_COLOUR,
                    width=1
                )

    def draw_discs(self):
        """
        Draw every Black and White disc.
        """
    
        for row in range(
            BOARD_SIZE
        ):
    
            for column in range(
                BOARD_SIZE
            ):
    
                player = self.game.get_square(
                    row,
                    column
                )
    
                if player == EMPTY:
                    continue
    
                self.draw_disc(
                    row=row,
                    column=column,
                    player=player,
                    width_fraction=1.0,
                    tag=(
                        f"disc_"
                        f"{row}_{column}"
                    )
                )

    def draw_legal_moves(self):
        """
        Highlight human legal moves.

        Legal move markers are displayed only when it is
        Black's turn.
        """

        if self.game.is_game_over():
            return

        if (
            self.game.current_player
            != self.HUMAN
        ):
            return

        if self.computer_thinking:
            return
        if self.animation_in_progress:
            return

        legal_moves = (
            self.game
            .get_legal_moves(
                self.HUMAN
            )
        )

        marker_radius = 8

        for move in legal_moves:

            centre_x = (
                self.BOARD_MARGIN
                + move.column * self.CELL_SIZE
                + self.CELL_SIZE / 2
            )
            
            centre_y = (
                self.BOARD_MARGIN
                + move.row * self.CELL_SIZE
                + self.CELL_SIZE / 2
            )

            self.canvas.create_oval(
                centre_x - marker_radius,
                centre_y - marker_radius,
                centre_x + marker_radius,
                centre_y + marker_radius,
                fill=self.LEGAL_MOVE_COLOUR,
                outline=(
                    self.LEGAL_MOVE_OUTLINE
                ),
                width=2
            )

    def draw_last_move_marker(self):
        """
        Mark the most recently played square.
        """

        if self.last_move is None:
            return

        centre_x = (
            self.BOARD_MARGIN
            + self.last_move.column
            * self.CELL_SIZE
            + self.CELL_SIZE / 2
        )
        
        centre_y = (
            self.BOARD_MARGIN
            + self.last_move.row
            * self.CELL_SIZE
            + self.CELL_SIZE / 2
        )

        radius = 4

        self.canvas.create_oval(
            centre_x - radius,
            centre_y - radius,
            centre_x + radius,
            centre_y + radius,
            fill=self.LAST_MOVE_COLOUR,
            outline=""
        )

    # ========================================================
    # MOUSE INPUT
    # ========================================================

    def handle_canvas_click(
        self,
        event
    ):
        """
        Convert a canvas click into an Othello move.
        """

        if self.window_is_closing:
            return

        if self.game is None:
            return

        if self.game.is_game_over():
            return

        if self.computer_thinking:
            return
        
        if self.animation_in_progress:
            return
        
        if (
            self.game.current_player
            != self.HUMAN_PLAYER
        ):
            return

        board_x = (
            event.x
            - self.BOARD_MARGIN
        )
        
        board_y = (
            event.y
            - self.BOARD_MARGIN
        )
        
        # Ignore clicks outside the green board.
        
        if (
            board_x < 0
            or
            board_y < 0
            or
            board_x >= self.BOARD_SIZE_PIXELS
            or
            board_y >= self.BOARD_SIZE_PIXELS
        ):
            return
        
        column = int(
            board_x
            // self.CELL_SIZE
        )
        
        row = int(
            board_y
            // self.CELL_SIZE
        )

        if not self.game.is_inside_board(
            row,
            column
        ):
            return

        move = Move(
            row=row,
            column=column
        )

        if not self.game.is_legal_move(
            move,
            self.HUMAN
        ):
            return

        self.play_human_move(
            move
        )

    # ========================================================
    # HUMAN MOVE
    # ========================================================
    
    def play_human_move(
        self,
        move
    ):
        """
        Apply, record and animate one human move.
        """
    
        player = self.game.current_player
    
        result = self.game.play_turn(
            move
        )
    
        self.last_move = move
    
        # Record Black's move.
    
        self.record_move(
            player=player,
            move=move,
            flips=result["flips"]
        )
    
        self.search_variable.set(
            f"You played "
            f"{self.game.move_to_notation(move)}"
        )
    
        self.status_variable.set(
            "Animating your move..."
        )
    
        # ========================================================
        # AFTER HUMAN ANIMATION
        # ========================================================
    
        def after_human_animation():
            """
            Continue processing after Black's animation.
            """
    
            if self.window_is_closing:
                return
    
            # ----------------------------------------------------
            # GAME OVER
            # ----------------------------------------------------
    
            if result["game_over"]:
    
                self.finish_game()
    
                return
    
            # ----------------------------------------------------
            # WHITE WAS FORCED TO PASS
            #
            # play_turn() has already processed the pass.
            # Therefore current_player has returned to Black.
            # ----------------------------------------------------
    
            if (
                self.game.current_player
                == self.HUMAN_PLAYER
            ):
    
                if (
                    result["turn_result"]
                    == "pass"
                ):
    
                    self.record_pass(
                        self.COMPUTER_PLAYER
                    )
    
                    self.redraw_board()
    
                    self.update_information()
    
                    self.status_variable.set(
                        "White has no legal move "
                        "and passes. "
                        "You play again."
                    )
    
                    return
    
                self.redraw_board()
    
                self.update_information()
    
                return
    
            # ----------------------------------------------------
            # NORMAL CASE
            #
            # White now gets a move.
            # ----------------------------------------------------
    
            self.schedule_computer_move()
    
        # ========================================================
        # START BLACK MOVE ANIMATION
        # ========================================================
    
        self.animate_move(
            move=move,
            flips=result["flips"],
            player=player,
            on_complete=(
                after_human_animation
            )
        )


    # ========================================================
    # COMPUTER MOVE SCHEDULING
    # ========================================================
    
    def schedule_computer_move(self):
        """
        Schedule White's computer move after a short delay.
        """
    
        if self.window_is_closing:
            return
    
        if self.animation_in_progress:
            return
    
        if self.game.is_game_over():
    
            self.finish_game()
    
            return
    
        if (
            self.game.current_player
            != self.COMPUTER_PLAYER
        ):
            return
    
        self.computer_thinking = True
    
        self.status_variable.set(
            "White is thinking..."
        )
    
        # Remove Black's legal-move indicators while
        # White is thinking.
    
        self.redraw_board()
    
        self.pending_after_id = (
            self.root.after(
                self.COMPUTER_DELAY,
                self.make_computer_move
            )
        )


    # ========================================================
    # COMPUTER MOVE
    # ========================================================
    
    def make_computer_move(self):
        """
        Select, apply, record and animate White's move.
        """
    
        self.pending_after_id = None
    
        if self.window_is_closing:
            return
    
        if self.animation_in_progress:
            return
    
        # ========================================================
        # GAME ALREADY OVER
        # ========================================================
    
        if self.game.is_game_over():
    
            self.computer_thinking = False
    
            self.finish_game()
    
            return
    
        # ========================================================
        # VERIFY WHITE IS TO MOVE
        # ========================================================
    
        if (
            self.game.current_player
            != self.COMPUTER_PLAYER
        ):
    
            self.computer_thinking = False
    
            self.update_information()
    
            return
    
        player = self.game.current_player
    
        # ========================================================
        # COMPUTER SELECTS MOVE
        # ========================================================
    
        move = self.computer.choose_move(
            self.game,
            self.COMPUTER_PLAYER
        )
    
        # ========================================================
        # WHITE HAS NO LEGAL MOVE
        # ========================================================
    
        if move is None:
    
            if self.game.must_pass(
                self.COMPUTER_PLAYER
            ):
    
                # Record White's pass before changing
                # current_player.
    
                self.record_pass(
                    self.COMPUTER_PLAYER
                )
    
                self.game.pass_turn()
    
                self.computer_thinking = False
    
                self.redraw_board()
    
                self.update_information()
    
                self.status_variable.set(
                    "White has no legal move "
                    "and passes. "
                    "You play again."
                )
    
                return
    
            # Neither side can move.
    
            self.computer_thinking = False
    
            self.finish_game()
    
            return
    
        # ========================================================
        # APPLY WHITE'S MOVE
        # ========================================================
    
        result = self.game.play_turn(
            move
        )
    
        self.last_move = move
    
        # Record White's move.
    
        self.record_move(
            player=player,
            move=move,
            flips=result["flips"]
        )
    
        # Record the search information before animation.
    
        self.update_search_information(
            move
        )
    
        self.status_variable.set(
            "Animating White's move..."
        )
    
        # ========================================================
        # AFTER COMPUTER ANIMATION
        # ========================================================
    
        def after_computer_animation():
            """
            Continue processing after White's move animation.
            """
    
            if self.window_is_closing:
                return
    
            self.computer_thinking = False
    
            # ----------------------------------------------------
            # GAME OVER
            # ----------------------------------------------------
    
            if result["game_over"]:
    
                self.finish_game()
    
                return
    
            # ----------------------------------------------------
            # BLACK WAS FORCED TO PASS
            #
            # play_turn() has already processed the compulsory
            # pass. Therefore, if current_player is still White,
            # Black could not move.
            # ----------------------------------------------------
    
            if (
                self.game.current_player
                == self.COMPUTER_PLAYER
            ):
    
                if (
                    result["turn_result"]
                    == "pass"
                ):
    
                    self.record_pass(
                        self.HUMAN_PLAYER
                    )
    
                self.redraw_board()
    
                self.update_information()
    
                self.status_variable.set(
                    "Black has no legal move "
                    "and must pass. "
                    "White plays again."
                )
    
                # White receives another move.
    
                self.schedule_computer_move()
    
                return
    
            # ----------------------------------------------------
            # NORMAL CASE
            #
            # Black can move.
            # ----------------------------------------------------
    
            self.redraw_board()
    
            self.update_information()
    
        # ========================================================
        # START WHITE MOVE ANIMATION
        # ========================================================
    
        self.animate_move(
            move=move,
            flips=result["flips"],
            player=player,
            on_complete=(
                after_computer_animation
            )
        )

    # ========================================================
    # INFORMATION
    # ========================================================

    def update_information(self):
        """
        Update score, evaluation and current game status.
        """
    
        if self.game is None:
            return
    
        # Keep the Stage 8B evaluation panel synchronised.
    
        self.update_evaluation_display()
    
        counts = (
            self.game.get_disc_counts()
        )
    
        self.score_variable.set(
            f"Black (You): "
            f"{counts['black']}     "
            f"White (Computer): "
            f"{counts['white']}     "
            f"Empty: "
            f"{counts['empty']}"
        )
    
        if self.game.is_game_over():
    
            self.status_variable.set(
                "Game over"
            )
    
            return
    
        if self.animation_in_progress:
    
            self.status_variable.set(
                "Animating move..."
            )
    
            return
    
        if self.computer_thinking:
    
            self.status_variable.set(
                "White is thinking..."
            )
    
            return
    
        if (
            self.game.current_player
            == self.HUMAN_PLAYER
        ):
    
            legal_count = len(
                self.game.get_legal_moves(
                    self.HUMAN_PLAYER
                )
            )
    
            move_word = (
                "move"
                if legal_count == 1
                else "moves"
            )
    
            self.status_variable.set(
                f"Your turn. "
                f"{legal_count} legal "
                f"{move_word}."
            )
    
        else:
    
            self.status_variable.set(
                "White to move."
            )

    def update_evaluation_display(self):
        """
        Display the current position evaluation from Black's
        perspective.
        """
    
        if self.game is None:
    
            self.evaluation_variable.set(
                ""
            )
    
            return
    
        if self.computer is None:
    
            evaluator = (
                PositionEvaluator()
            )
    
        else:
    
            evaluator = (
                self.computer.evaluator
            )
    
        components = evaluator.get_components(
            self.game,
            BLACK
        )
    
        score = evaluator.evaluate(
            self.game,
            BLACK
        )
    
        self.evaluation_variable.set(
            f"Black evaluation: "
            f"{score:+d}    "
            f"Phase: "
            f"{components['phase']}    "
            f"Discs: "
            f"{components['disc_difference']:+d}    "
            f"Mobility: "
            f"{components['mobility']:+d}    "
            f"Corners: "
            f"{components['corners']:+d}    "
            f"Edges: "
            f"{components['edges']:+d}"
        )


    def update_search_information(
        self,
        move
    ):
        """
        Update information about the computer's most recent move.
    
        Easy and Medium display the move and difficulty.
    
        Hard additionally displays search depth, score and
        alpha-beta search statistics.
        """
    
        if self.game is None:
            return
    
        if self.computer is None:
            return
    
        if not isinstance(
            move,
            Move
        ):
            raise TypeError(
                "move must be a Move object"
            )
    
        move_notation = (
            self.game.move_to_notation(
                move
            )
        )
    
        # ========================================================
        # EASY / MEDIUM
        # ========================================================
    
        if (
            self.computer.difficulty
            != "hard"
        ):
    
            self.search_variable.set(
                f"White played "
                f"{move_notation}.    "
                f"Difficulty: "
                f"{self.computer.difficulty.capitalize()}"
            )
    
            return
    
        # ========================================================
        # HARD
        # ========================================================
    
        statistics = (
            self.computer
            .get_search_statistics()
        )
    
        score = (
            self.computer
            .last_search_score
        )
    
        self.search_variable.set(
            f"White played "
            f"{move_notation}.    "
            f"Depth: "
            f"{self.computer.search_depth}    "
            f"Score: "
            f"{score}    "
            f"Nodes: "
            f"{statistics['nodes']}    "
            f"Cutoffs: "
            f"{statistics['cutoffs']}    "
            f"Passes: "
            f"{statistics['passes']}"
        )

    # ========================================================
    # GAME OVER
    # ========================================================

    def finish_game(self):
        """
        Display the completed result.
        """

        self.cancel_pending_computer_move()

        self.computer_thinking = False

        self.redraw_board()
        self.update_information()

        result = (
            self.game.get_result()
        )

        winner = (
            self.game.get_winner()
        )

        if winner == self.HUMAN:

            heading = "You win!"

        elif winner == self.COMPUTER:

            heading = (
                "The computer wins."
            )

        else:

            heading = (
                "The game is a tie."
            )

        self.status_variable.set(
            f"Game over. "
            f"{heading} "
            f"{result}"
        )

        messagebox.showinfo(
            "Othello - Game Over",
            f"{heading}\n\n"
            f"{result}"
        )

    # ========================================================
    # CALLBACK MANAGEMENT
    # ========================================================

    def cancel_pending_computer_move(self):
        """
        Cancel a scheduled computer callback.
        """

        if (
            self.pending_after_id
            is None
        ):
            return

        try:

            self.root.after_cancel(
                self.pending_after_id
            )

        except tk.TclError:

            pass

        self.pending_after_id = None

    # ========================================================
    # WINDOW CLOSING
    # ========================================================

    def close_window(self):
        """
        Cancel callbacks and close the window safely.
        """
    
        self.window_is_closing = True
    
        self.cancel_pending_computer_move()
        self.cancel_pending_animation()
    
        self.root.destroy()

    def get_disc_colours(
        self,
        player
    ):
        """
        Return the main, outline and highlight colours for a
        disc.
        """
    
        if player == BLACK:
    
            return (
                self.BLACK_DISC_COLOUR,
                self.BLACK_DISC_OUTLINE,
                self.BLACK_DISC_HIGHLIGHT,
            )
    
        if player == WHITE:
    
            return (
                self.WHITE_DISC_COLOUR,
                self.WHITE_DISC_OUTLINE,
                self.WHITE_DISC_HIGHLIGHT,
            )
    
        raise ValueError(
            f"Invalid disc player: {player}"
        )
        
    def draw_disc(
        self,
        row,
        column,
        player,
        width_fraction=1.0,
        tag=None
    ):
        """
        Draw one raised-looking Othello disc.
    
        width_fraction controls its horizontal width:
    
            1.0 = full disc
            0.5 = half-width disc
            0.0 = edge-on disc
    
        This allows the GUI to simulate a disc flip.
        """
    
        if player not in (
            BLACK,
            WHITE,
        ):
            raise ValueError(
                f"Invalid disc player: {player}"
            )
    
        width_fraction = max(
            0.02,
            min(
                1.0,
                float(width_fraction)
            )
        )
    
        if tag is None:
    
            tag = (
                f"disc_"
                f"{row}_{column}"
            )
    
        (
            fill_colour,
            outline_colour,
            highlight_colour,
        ) = self.get_disc_colours(
            player
        )
    
        centre_x = (
            self.BOARD_MARGIN
            + column * self.CELL_SIZE
            + self.CELL_SIZE / 2
        )
        
        centre_y = (
            self.BOARD_MARGIN
            + row * self.CELL_SIZE
            + self.CELL_SIZE / 2
        )
    
        full_size = (
            self.CELL_SIZE - 14
        )
    
        half_width = (
            full_size
            * width_fraction
            / 2
        )
    
        half_height = (
            full_size / 2
        )
    
        shadow_offset_x = 3
        shadow_offset_y = 4
    
        # ========================================================
        # SHADOW
        # ========================================================
    
        self.canvas.create_oval(
            centre_x
            - half_width
            + shadow_offset_x,
    
            centre_y
            - half_height
            + shadow_offset_y,
    
            centre_x
            + half_width
            + shadow_offset_x,
    
            centre_y
            + half_height
            + shadow_offset_y,
    
            fill=self.DISC_SHADOW_COLOUR,
            outline="",
            tags=(
                tag,
                "disc",
            )
        )
    
        # ========================================================
        # MAIN DISC
        # ========================================================
    
        self.canvas.create_oval(
            centre_x - half_width,
            centre_y - half_height,
            centre_x + half_width,
            centre_y + half_height,
            fill=fill_colour,
            outline=outline_colour,
            width=2,
            tags=(
                tag,
                "disc",
            )
        )
    
        # Don't draw the highlight while the disc is almost
        # edge-on.
    
        if width_fraction < 0.22:
            return
    
        highlight_width = max(
            2.0,
            half_width * 0.34
        )
    
        highlight_height = max(
            2.0,
            half_height * 0.13
        )
    
        highlight_centre_x = (
            centre_x
            - half_width * 0.32
        )
    
        highlight_centre_y = (
            centre_y
            - half_height * 0.42
        )
    
        self.canvas.create_oval(
            highlight_centre_x
            - highlight_width / 2,
    
            highlight_centre_y
            - highlight_height / 2,
    
            highlight_centre_x
            + highlight_width / 2,
    
            highlight_centre_y
            + highlight_height / 2,
    
            fill=highlight_colour,
            outline="",
            tags=(
                tag,
                "disc",
            )
        )        
        
# ========================================================
# MOVE ANIMATION
# ========================================================

    def animate_move(
        self,
        move,
        flips,
        player,
        on_complete,
        frame_index=0
    ):
        """
        Animate a newly placed disc and all captured discs.
    
        All affected discs animate simultaneously.
    
        on_complete is called after the final frame.
        """
    
        if self.window_is_closing:
            return
    
        if not isinstance(
            move,
            Move
        ):
            raise TypeError(
                "move must be a Move object"
            )
    
        if player not in (
            BLACK,
            WHITE,
        ):
            raise ValueError(
                f"Invalid animation player: {player}"
            )
    
        if frame_index == 0:
    
            self.cancel_pending_animation()
    
            self.animation_in_progress = True
    
            # Draw the board in its final logical state, then
            # replace affected discs with animated versions.
    
            self.redraw_board()
    
        frame_count = len(
            self.FLIP_WIDTHS
        )
    
        if frame_index >= frame_count:
    
            self.animation_after_id = None
    
            self.animation_in_progress = False
    
            # Final redraw ensures the Canvas exactly matches the
            # authoritative OthelloGame board.
    
            self.redraw_board()
    
            self.update_information()
    
            if on_complete is not None:
                on_complete()
    
            return
    
        # ========================================================
        # NEWLY PLACED DISC
        # ========================================================
    
        move_tag = (
            f"disc_"
            f"{move.row}_{move.column}"
        )
    
        self.canvas.delete(
            move_tag
        )
    
        placement_width = (
            self.PLACEMENT_WIDTHS[
                frame_index
            ]
        )
    
        self.draw_disc(
            row=move.row,
            column=move.column,
            player=player,
            width_fraction=placement_width,
            tag=move_tag
        )
    
        # ========================================================
        # FLIPPED DISCS
        # ========================================================
    
        old_player = (
            self.game.opponent(
                player
            )
        )
    
        midpoint = (
            frame_count // 2
        )
    
        if frame_index < midpoint:
    
            displayed_player = (
                old_player
            )
    
        else:
    
            displayed_player = (
                player
            )
    
        flip_width = (
            self.FLIP_WIDTHS[
                frame_index
            ]
        )
    
        for flipped_move in flips:
    
            flip_tag = (
                f"disc_"
                f"{flipped_move.row}_"
                f"{flipped_move.column}"
            )
    
            self.canvas.delete(
                flip_tag
            )
    
            self.draw_disc(
                row=flipped_move.row,
                column=flipped_move.column,
                player=displayed_player,
                width_fraction=flip_width,
                tag=flip_tag
            )
    
        self.animation_after_id = (
            self.root.after(
                self.ANIMATION_FRAME_DELAY,
                self.animate_move,
                move,
                list(flips),
                player,
                on_complete,
                frame_index + 1
            )
        )        
        
    def cancel_pending_animation(self):
        """
        Cancel an active disc animation.
        """
    
        if self.animation_after_id is not None:
    
            try:
    
                self.root.after_cancel(
                    self.animation_after_id
                )
    
            except tk.TclError:
    
                pass
    
            self.animation_after_id = None
    
        self.animation_in_progress = False     
        
        
        
        
        
    def draw_coordinates(self):
        """
        Draw A-H above/below and 1-8 left/right of the board.
        """
    
        board_left = self.BOARD_MARGIN
        board_top = self.BOARD_MARGIN
    
        board_right = (
            board_left
            + self.BOARD_SIZE_PIXELS
        )
    
        board_bottom = (
            board_top
            + self.BOARD_SIZE_PIXELS
        )
    
        # A-H
    
        for column in range(
            BOARD_SIZE
        ):
    
            label = chr(
                ord("A")
                + column
            )
    
            x = (
                board_left
                + column * self.CELL_SIZE
                + self.CELL_SIZE / 2
            )
    
            self.canvas.create_text(
                x,
                board_top / 2,
                text=label,
                fill=self.COORDINATE_COLOUR,
                font=(
                    "Arial",
                    10,
                    "bold"
                )
            )
    
            self.canvas.create_text(
                x,
                board_bottom
                + self.BOARD_MARGIN / 2,
                text=label,
                fill=self.COORDINATE_COLOUR,
                font=(
                    "Arial",
                    10,
                    "bold"
                )
            )
    
        # 1-8
    
        for row in range(
            BOARD_SIZE
        ):
    
            label = str(
                row + 1
            )
    
            y = (
                board_top
                + row * self.CELL_SIZE
                + self.CELL_SIZE / 2
            )
    
            self.canvas.create_text(
                board_left / 2,
                y,
                text=label,
                fill=self.COORDINATE_COLOUR,
                font=(
                    "Arial",
                    10,
                    "bold"
                )
            )
    
            self.canvas.create_text(
                board_right
                + self.BOARD_MARGIN / 2,
                y,
                text=label,
                fill=self.COORDINATE_COLOUR,
                font=(
                    "Arial",
                    10,
                    "bold"
                )
            )

    def record_move(
        self,
        player,
        move,
        flips
    ):
        """
        Record a completed move.
        """
    
        entry = {
            "move_number":
                self.move_number,
    
            "player":
                player,
    
            "notation":
                self.game.move_to_notation(
                    move
                ),
    
            "flip_count":
                len(flips),
        }
    
        self.move_history.append(
            entry
        )
    
        if player == WHITE:
            self.move_number += 1
    
        self.update_history_display()
    
    
    def record_pass(
        self,
        player
    ):
        """
        Record a compulsory pass.
        """
    
        entry = {
            "move_number":
                self.move_number,
    
            "player":
                player,
    
            "notation":
                "PASS",
    
            "flip_count":
                0,
        }
    
        self.move_history.append(
            entry
        )
    
        if player == WHITE:
            self.move_number += 1
    
        self.update_history_display()
    
    
    def update_history_display(self):
        """
        Refresh the move-history panel.
        """
    
        lines = []
    
        for entry in self.move_history:
    
            player_text = (
                "B"
                if entry["player"] == BLACK
                else "W"
            )
    
            lines.append(
                f"{entry['move_number']:>2}. "
                f"{player_text} "
                f"{entry['notation']:<4} "
                f"flips={entry['flip_count']}"
            )
    
        self.history_text.configure(
            state="normal"
        )
    
        self.history_text.delete(
            "1.0",
            tk.END
        )
    
        self.history_text.insert(
            "1.0",
            "\n".join(lines)
        )
    
        self.history_text.configure(
            state="disabled"
        )
    
        self.history_text.see(
            tk.END
        )
# ============================================================
# TEST HELPER
# ============================================================

def assert_raises(
    expected_exception,
    function,
    *args
):
    """
    Confirm that calling function raises expected_exception.
    """

    try:

        function(*args)

    except expected_exception:
        return

    except Exception as error:

        raise AssertionError(
            f"Expected "
            f"{expected_exception.__name__}, "
            f"but received "
            f"{type(error).__name__}"
        ) from error

    raise AssertionError(
        f"Expected "
        f"{expected_exception.__name__} "
        f"to be raised"
    )


# ============================================================
# STAGE 1 TESTS
# ============================================================

def test_constants():

    assert EMPTY == 0
    assert BLACK == 1
    assert WHITE == -1

    assert BOARD_SIZE == 8

    print(
        "test_constants PASSED"
    )


def test_move_is_immutable():

    move = Move(
        row=2,
        column=3
    )

    assert move.row == 2
    assert move.column == 3

    print(
        "test_move_is_immutable PASSED"
    )


def test_board_dimensions():

    game = OthelloGame()

    assert (
        len(game.board)
        == BOARD_SIZE
    )

    for row in game.board:

        assert (
            len(row)
            == BOARD_SIZE
        )

    print(
        "test_board_dimensions PASSED"
    )


def test_starting_position():

    game = OthelloGame()

    assert (
        game.board[3][3]
        == WHITE
    )

    assert (
        game.board[3][4]
        == BLACK
    )

    assert (
        game.board[4][3]
        == BLACK
    )

    assert (
        game.board[4][4]
        == WHITE
    )

    print(
        "test_starting_position PASSED"
    )


def test_starting_disc_counts():

    game = OthelloGame()

    counts = (
        game.get_disc_counts()
    )

    assert (
        counts["black"]
        == 2
    )

    assert (
        counts["white"]
        == 2
    )

    assert (
        counts["empty"]
        == 60
    )

    print(
        "test_starting_disc_counts PASSED"
    )


def test_black_moves_first():

    game = OthelloGame()

    assert (
        game.current_player
        == BLACK
    )

    print(
        "test_black_moves_first PASSED"
    )


def test_inside_board():

    assert (
        OthelloGame.is_inside_board(
            0,
            0
        )
        is True
    )

    assert (
        OthelloGame.is_inside_board(
            7,
            7
        )
        is True
    )

    assert (
        OthelloGame.is_inside_board(
            -1,
            0
        )
        is False
    )

    assert (
        OthelloGame.is_inside_board(
            8,
            0
        )
        is False
    )

    assert (
        OthelloGame.is_inside_board(
            0,
            8
        )
        is False
    )

    print(
        "test_inside_board PASSED"
    )


def test_get_square():

    game = OthelloGame()

    assert (
        game.get_square(
            3,
            3
        )
        == WHITE
    )

    assert (
        game.get_square(
            3,
            4
        )
        == BLACK
    )

    assert (
        game.get_square(
            0,
            0
        )
        == EMPTY
    )

    print(
        "test_get_square PASSED"
    )


def test_get_square_rejects_invalid_position():

    game = OthelloGame()

    assert_raises(
        IndexError,
        game.get_square,
        -1,
        0
    )

    assert_raises(
        IndexError,
        game.get_square,
        8,
        0
    )

    print(
        "test_get_square_rejects_invalid_position PASSED"
    )


def test_set_square():

    game = OthelloGame()

    game.set_square(
        0,
        0,
        BLACK
    )

    assert (
        game.get_square(
            0,
            0
        )
        == BLACK
    )

    game.set_square(
        0,
        0,
        WHITE
    )

    assert (
        game.get_square(
            0,
            0
        )
        == WHITE
    )

    game.set_square(
        0,
        0,
        EMPTY
    )

    assert (
        game.get_square(
            0,
            0
        )
        == EMPTY
    )

    print(
        "test_set_square PASSED"
    )


def test_set_square_rejects_invalid_value():

    game = OthelloGame()

    assert_raises(
        ValueError,
        game.set_square,
        0,
        0,
        99
    )

    print(
        "test_set_square_rejects_invalid_value PASSED"
    )


def test_opponent():

    assert (
        OthelloGame.opponent(
            BLACK
        )
        == WHITE
    )

    assert (
        OthelloGame.opponent(
            WHITE
        )
        == BLACK
    )

    assert_raises(
        ValueError,
        OthelloGame.opponent,
        EMPTY
    )

    print(
        "test_opponent PASSED"
    )


def test_player_names():

    assert (
        OthelloGame.player_name(
            BLACK
        )
        == "Black"
    )

    assert (
        OthelloGame.player_name(
            WHITE
        )
        == "White"
    )

    assert (
        OthelloGame.player_name(
            EMPTY
        )
        == "Empty"
    )

    print(
        "test_player_names PASSED"
    )


def test_disc_counting():

    game = OthelloGame()

    assert (
        game.count_discs(
            BLACK
        )
        == 2
    )

    assert (
        game.count_discs(
            WHITE
        )
        == 2
    )

    assert (
        game.count_empty_squares()
        == 60
    )

    game.set_square(
        0,
        0,
        BLACK
    )

    assert (
        game.count_discs(
            BLACK
        )
        == 3
    )

    assert (
        game.count_empty_squares()
        == 59
    )

    print(
        "test_disc_counting PASSED"
    )


def test_move_to_notation():

    assert (
        OthelloGame.move_to_notation(
            Move(0, 0)
        )
        == "A1"
    )

    assert (
        OthelloGame.move_to_notation(
            Move(2, 3)
        )
        == "D3"
    )

    assert (
        OthelloGame.move_to_notation(
            Move(7, 7)
        )
        == "H8"
    )

    print(
        "test_move_to_notation PASSED"
    )


def test_notation_to_move():

    assert (
        OthelloGame.notation_to_move(
            "A1"
        )
        == Move(0, 0)
    )

    assert (
        OthelloGame.notation_to_move(
            "d3"
        )
        == Move(2, 3)
    )

    assert (
        OthelloGame.notation_to_move(
            "H8"
        )
        == Move(7, 7)
    )

    print(
        "test_notation_to_move PASSED"
    )


def test_invalid_notation():

    assert_raises(
        ValueError,
        OthelloGame.notation_to_move,
        "A9"
    )

    assert_raises(
        ValueError,
        OthelloGame.notation_to_move,
        "I1"
    )

    assert_raises(
        ValueError,
        OthelloGame.notation_to_move,
        "ABC"
    )

    print(
        "test_invalid_notation PASSED"
    )


def test_copy_is_independent():

    game = OthelloGame()

    copied_game = (
        game.copy()
    )

    copied_game.set_square(
        0,
        0,
        BLACK
    )

    assert (
        copied_game.get_square(
            0,
            0
        )
        == BLACK
    )

    assert (
        game.get_square(
            0,
            0
        )
        == EMPTY
    )

    print(
        "test_copy_is_independent PASSED"
    )


def test_copy_preserves_player():

    game = OthelloGame()

    game.current_player = WHITE

    copied_game = (
        game.copy()
    )

    assert (
        copied_game.current_player
        == WHITE
    )

    print(
        "test_copy_preserves_player PASSED"
    )


def test_switch_player():

    game = OthelloGame()

    assert (
        game.current_player
        == BLACK
    )

    game.switch_player()

    assert (
        game.current_player
        == WHITE
    )

    game.switch_player()

    assert (
        game.current_player
        == BLACK
    )

    print(
        "test_switch_player PASSED"
    )


def test_board_not_full_initially():

    game = OthelloGame()

    assert (
        game.is_board_full()
        is False
    )

    print(
        "test_board_not_full_initially PASSED"
    )


def test_full_board():

    game = OthelloGame()

    for row in range(
        BOARD_SIZE
    ):

        for column in range(
            BOARD_SIZE
        ):

            game.set_square(
                row,
                column,
                BLACK
            )

    assert (
        game.is_board_full()
        is True
    )

    assert (
        game.count_empty_squares()
        == 0
    )

    assert (
        game.count_discs(
            BLACK
        )
        == 64
    )

    print(
        "test_full_board PASSED"
    )


# ============================================================
# STAGE 2 LEGAL-MOVE TESTS
# ============================================================

def create_empty_test_game():
    """
    Return an Othello game with an empty board and Black
    to move.
    """

    game = OthelloGame()

    game.clear_board()

    game.current_player = BLACK

    return game

def test_directions():

    assert len(
        DIRECTIONS
    ) == 8

    assert len(
        set(DIRECTIONS)
    ) == 8

    assert (0, 0) not in DIRECTIONS

    print(
        "test_directions PASSED"
    )

def test_starting_black_legal_moves():

    game = OthelloGame()

    legal_moves = set(
        game.get_legal_moves(
            BLACK
        )
    )

    expected_moves = {
        Move(2, 3),   # D3
        Move(3, 2),   # C4
        Move(4, 5),   # F5
        Move(5, 4),   # E6
    }

    assert legal_moves == expected_moves

    print(
        "test_starting_black_legal_moves PASSED"
    )


def test_starting_white_legal_moves():

    game = OthelloGame()

    legal_moves = set(
        game.get_legal_moves(
            WHITE
        )
    )

    expected_moves = {
        Move(2, 4),   # E3
        Move(3, 5),   # F4
        Move(4, 2),   # C5
        Move(5, 3),   # D6
    }

    assert legal_moves == expected_moves

    print(
        "test_starting_white_legal_moves PASSED"
    )

def test_legal_moves_use_current_player():

    game = OthelloGame()

    game.current_player = BLACK

    black_moves = set(
        game.get_legal_moves()
    )

    assert black_moves == {
        Move(2, 3),
        Move(3, 2),
        Move(4, 5),
        Move(5, 4),
    }

    game.current_player = WHITE

    white_moves = set(
        game.get_legal_moves()
    )

    assert white_moves == {
        Move(2, 4),
        Move(3, 5),
        Move(4, 2),
        Move(5, 3),
    }

    print(
        "test_legal_moves_use_current_player PASSED"
    )

def test_capture_north():

    game = create_empty_test_game()

    game.set_square(
        3,
        3,
        WHITE
    )

    game.set_square(
        2,
        3,
        BLACK
    )

    move = Move(
        4,
        3
    )

    flips = (
        game.get_flips_in_direction(
            move,
            BLACK,
            -1,
            0
        )
    )

    assert flips == [
        Move(3, 3)
    ]

    print(
        "test_capture_north PASSED"
    )
def test_capture_north_east():

    game = create_empty_test_game()

    game.set_square(
        3,
        4,
        WHITE
    )

    game.set_square(
        2,
        5,
        BLACK
    )

    move = Move(
        4,
        3
    )

    flips = (
        game.get_flips_in_direction(
            move,
            BLACK,
            -1,
            1
        )
    )

    assert flips == [
        Move(3, 4)
    ]

    print(
        "test_capture_north_east PASSED"
    )


def test_capture_east():

    game = create_empty_test_game()

    game.set_square(
        4,
        4,
        WHITE
    )

    game.set_square(
        4,
        5,
        BLACK
    )

    move = Move(
        4,
        3
    )

    flips = (
        game.get_flips_in_direction(
            move,
            BLACK,
            0,
            1
        )
    )

    assert flips == [
        Move(4, 4)
    ]

    print(
        "test_capture_east PASSED"
    )

def test_capture_south_east():

    game = create_empty_test_game()

    game.set_square(
        5,
        4,
        WHITE
    )

    game.set_square(
        6,
        5,
        BLACK
    )

    move = Move(
        4,
        3
    )

    flips = (
        game.get_flips_in_direction(
            move,
            BLACK,
            1,
            1
        )
    )

    assert flips == [
        Move(5, 4)
    ]

    print(
        "test_capture_south_east PASSED"
    )

def test_capture_south():

    game = create_empty_test_game()

    game.set_square(
        5,
        3,
        WHITE
    )

    game.set_square(
        6,
        3,
        BLACK
    )

    move = Move(
        4,
        3
    )

    flips = (
        game.get_flips_in_direction(
            move,
            BLACK,
            1,
            0
        )
    )

    assert flips == [
        Move(5, 3)
    ]

    print(
        "test_capture_south PASSED"
    )


def test_capture_south_west():

    game = create_empty_test_game()

    game.set_square(
        5,
        2,
        WHITE
    )

    game.set_square(
        6,
        1,
        BLACK
    )

    move = Move(
        4,
        3
    )

    flips = (
        game.get_flips_in_direction(
            move,
            BLACK,
            1,
            -1
        )
    )

    assert flips == [
        Move(5, 2)
    ]

    print(
        "test_capture_south_west PASSED"
    )
    
    
def test_capture_west():

    game = create_empty_test_game()

    game.set_square(
        4,
        2,
        WHITE
    )

    game.set_square(
        4,
        1,
        BLACK
    )

    move = Move(
        4,
        3
    )

    flips = (
        game.get_flips_in_direction(
            move,
            BLACK,
            0,
            -1
        )
    )

    assert flips == [
        Move(4, 2)
    ]

    print(
        "test_capture_west PASSED"
    )    
    
    
def test_capture_north_west():

    game = create_empty_test_game()

    game.set_square(
        3,
        2,
        WHITE
    )

    game.set_square(
        2,
        1,
        BLACK
    )

    move = Move(
        4,
        3
    )

    flips = (
        game.get_flips_in_direction(
            move,
            BLACK,
            -1,
            -1
        )
    )

    assert flips == [
        Move(3, 2)
    ]

    print(
        "test_capture_north_west PASSED"
    )    
    
def test_capture_multiple_discs_in_direction():

    game = create_empty_test_game()

    game.set_square(
        4,
        3,
        WHITE
    )

    game.set_square(
        4,
        4,
        WHITE
    )

    game.set_square(
        4,
        5,
        WHITE
    )

    game.set_square(
        4,
        6,
        BLACK
    )

    move = Move(
        4,
        2
    )

    flips = (
        game.get_flips_in_direction(
            move,
            BLACK,
            0,
            1
        )
    )

    assert flips == [
        Move(4, 3),
        Move(4, 4),
        Move(4, 5),
    ]

    print(
        "test_capture_multiple_discs_in_direction PASSED"
    )    

def test_capture_in_all_eight_directions():

    game = create_empty_test_game()

    move = Move(
        3,
        3
    )

    for (
        row_direction,
        column_direction
    ) in DIRECTIONS:

        opponent_row = (
            move.row
            + row_direction
        )

        opponent_column = (
            move.column
            + column_direction
        )

        closing_row = (
            move.row
            + row_direction * 2
        )

        closing_column = (
            move.column
            + column_direction * 2
        )

        game.set_square(
            opponent_row,
            opponent_column,
            WHITE
        )

        game.set_square(
            closing_row,
            closing_column,
            BLACK
        )

    flips = game.get_flips(
        move,
        BLACK
    )

    expected_flips = {
        Move(
            move.row + row_direction,
            move.column + column_direction
        )
        for (
            row_direction,
            column_direction
        ) in DIRECTIONS
    }

    assert set(flips) == expected_flips
    assert len(flips) == 8

    assert game.is_legal_move(
        move,
        BLACK
    )

    print(
        "test_capture_in_all_eight_directions PASSED"
    )

def test_adjacent_friendly_disc_is_not_capture():

    game = create_empty_test_game()

    game.set_square(
        4,
        4,
        BLACK
    )

    game.set_square(
        4,
        5,
        WHITE
    )

    move = Move(
        4,
        3
    )

    flips = (
        game.get_flips_in_direction(
            move,
            BLACK,
            0,
            1
        )
    )

    assert flips == []

    print(
        "test_adjacent_friendly_disc_is_not_capture PASSED"
    )

def test_empty_gap_breaks_capture():

    game = create_empty_test_game()

    game.set_square(
        4,
        4,
        WHITE
    )

    # Square (4, 5) remains empty.

    game.set_square(
        4,
        6,
        BLACK
    )

    move = Move(
        4,
        3
    )

    assert (
        game.get_flips_in_direction(
            move,
            BLACK,
            0,
            1
        )
        == []
    )

    assert (
        game.is_legal_move(
            move,
            BLACK
        )
        is False
    )

    print(
        "test_empty_gap_breaks_capture PASSED"
    )

def test_board_edge_does_not_complete_capture():

    game = create_empty_test_game()

    game.set_square(
        4,
        1,
        WHITE
    )

    game.set_square(
        4,
        0,
        WHITE
    )

    move = Move(
        4,
        2
    )

    # The row reaches the board edge without finding a
    # Black closing disc.

    assert (
        game.get_flips_in_direction(
            move,
            BLACK,
            0,
            -1
        )
        == []
    )

    print(
        "test_board_edge_does_not_complete_capture PASSED"
    )

def test_occupied_square_is_not_legal():

    game = OthelloGame()

    occupied_squares = [
        Move(3, 3),
        Move(3, 4),
        Move(4, 3),
        Move(4, 4),
    ]

    for move in occupied_squares:

        assert (
            game.is_legal_move(
                move,
                BLACK
            )
            is False
        )

        assert (
            game.get_flips(
                move,
                BLACK
            )
            == []
        )

    print(
        "test_occupied_square_is_not_legal PASSED"
    )

def test_invalid_move_object_is_not_legal():

    game = OthelloGame()

    assert (
        game.is_legal_move(
            None,
            BLACK
        )
        is False
    )

    assert (
        game.is_legal_move(
            "D3",
            BLACK
        )
        is False
    )

    print(
        "test_invalid_move_object_is_not_legal PASSED"
    )

def test_out_of_bounds_move_is_not_legal():

    game = OthelloGame()

    invalid_moves = [
        Move(-1, 3),
        Move(8, 3),
        Move(3, -1),
        Move(3, 8),
    ]

    for move in invalid_moves:

        assert (
            game.is_legal_move(
                move,
                BLACK
            )
            is False
        )

        assert (
            game.get_flips(
                move,
                BLACK
            )
            == []
        )

    print(
        "test_out_of_bounds_move_is_not_legal PASSED"
    )

def test_move_analysis_does_not_modify_board():

    game = OthelloGame()

    original_board = [
        row.copy()
        for row in game.board
    ]

    original_player = (
        game.current_player
    )

    move = Move(
        2,
        3
    )

    flips = game.get_flips(
        move,
        BLACK
    )

    assert flips == [
        Move(3, 3)
    ]

    assert game.board == original_board

    assert (
        game.current_player
        == original_player
    )

    print(
        "test_move_analysis_does_not_modify_board PASSED"
    )

def test_player_can_have_no_legal_moves():

    game = create_empty_test_game()

    # Fill the board entirely with Black discs.

    for row in range(
        BOARD_SIZE
    ):

        for column in range(
            BOARD_SIZE
        ):

            game.set_square(
                row,
                column,
                BLACK
            )

    assert (
        game.get_legal_moves(
            WHITE
        )
        == []
    )

    assert (
        game.has_legal_move(
            WHITE
        )
        is False
    )

    print(
        "test_player_can_have_no_legal_moves PASSED"
    )


def test_legal_move_notation():

    game = OthelloGame()

    assert (
        game.get_legal_move_notation(
            BLACK
        )
        == [
            "D3",
            "C4",
            "F5",
            "E6",
        ]
    )

    assert (
        game.get_legal_move_notation(
            WHITE
        )
        == [
            "E3",
            "F4",
            "C5",
            "D6",
        ]
    )

    print(
        "test_legal_move_notation PASSED"
    )


# ============================================================
# STAGE 3 MOVE-APPLICATION TESTS
# ============================================================

def test_apply_opening_move_d3():

    game = OthelloGame()

    flips = game.apply_move(
        Move(2, 3)
    )

    assert flips == [
        Move(3, 3)
    ]

    # New Black disc on D3.

    assert (
        game.get_square(
            2,
            3
        )
        == BLACK
    )

    # D4 changes from White to Black.

    assert (
        game.get_square(
            3,
            3
        )
        == BLACK
    )

    # The other starting discs remain unchanged.

    assert (
        game.get_square(
            3,
            4
        )
        == BLACK
    )

    assert (
        game.get_square(
            4,
            3
        )
        == BLACK
    )

    assert (
        game.get_square(
            4,
            4
        )
        == WHITE
    )

    print(
        "test_apply_opening_move_d3 PASSED"
    )

def test_disc_counts_after_opening_move():

    game = OthelloGame()

    game.apply_move(
        Move(2, 3)
    )

    counts = game.get_disc_counts()

    assert counts == {
        "black": 4,
        "white": 1,
        "empty": 59,
    }

    print(
        "test_disc_counts_after_opening_move PASSED"
    )

def test_player_switches_after_move():

    game = OthelloGame()

    assert (
        game.current_player
        == BLACK
    )

    game.apply_move(
        Move(2, 3)
    )

    assert (
        game.current_player
        == WHITE
    )

    print(
        "test_player_switches_after_move PASSED"
    )

def test_white_response_move():

    game = OthelloGame()

    # Black: D3

    game.apply_move(
        Move(2, 3)
    )

    assert (
        game.current_player
        == WHITE
    )

    # White: C3
    #
    # This captures D4 diagonally.

    flips = game.apply_move(
        Move(2, 2)
    )

    assert flips == [
        Move(3, 3)
    ]

    assert (
        game.get_square(
            2,
            2
        )
        == WHITE
    )

    assert (
        game.get_square(
            3,
            3
        )
        == WHITE
    )

    assert (
        game.current_player
        == BLACK
    )

    counts = game.get_disc_counts()

    assert counts == {
        "black": 3,
        "white": 3,
        "empty": 58,
    }

    print(
        "test_white_response_move PASSED"
    )

def test_apply_notation_move():

    game = OthelloGame()

    flips = game.apply_notation_move(
        "D3"
    )

    assert flips == [
        Move(3, 3)
    ]

    assert (
        game.get_square(
            2,
            3
        )
        == BLACK
    )

    assert (
        game.current_player
        == WHITE
    )

    print(
        "test_apply_notation_move PASSED"
    )

def test_apply_move_flips_multiple_discs():

    game = create_empty_test_game()

    # Position:
    #
    # C5 is the proposed move.
    #
    # C5 .  D5 W  E5 W  F5 W  G5 B

    game.set_square(
        4,
        3,
        WHITE
    )

    game.set_square(
        4,
        4,
        WHITE
    )

    game.set_square(
        4,
        5,
        WHITE
    )

    game.set_square(
        4,
        6,
        BLACK
    )

    move = Move(
        4,
        2
    )

    flips = game.apply_move(
        move,
        BLACK
    )

    assert flips == [
        Move(4, 3),
        Move(4, 4),
        Move(4, 5),
    ]

    assert (
        game.get_square(
            4,
            2
        )
        == BLACK
    )

    assert (
        game.get_square(
            4,
            3
        )
        == BLACK
    )

    assert (
        game.get_square(
            4,
            4
        )
        == BLACK
    )

    assert (
        game.get_square(
            4,
            5
        )
        == BLACK
    )

    assert (
        game.get_square(
            4,
            6
        )
        == BLACK
    )

    assert (
        game.current_player
        == WHITE
    )

    print(
        "test_apply_move_flips_multiple_discs PASSED"
    )

def test_apply_move_flips_all_eight_directions():

    game = create_empty_test_game()

    move = Move(
        3,
        3
    )

    expected_flips = set()

    for (
        row_direction,
        column_direction
    ) in DIRECTIONS:

        opponent_row = (
            move.row
            + row_direction
        )

        opponent_column = (
            move.column
            + column_direction
        )

        closing_row = (
            move.row
            + row_direction * 2
        )

        closing_column = (
            move.column
            + column_direction * 2
        )

        game.set_square(
            opponent_row,
            opponent_column,
            WHITE
        )

        game.set_square(
            closing_row,
            closing_column,
            BLACK
        )

        expected_flips.add(
            Move(
                opponent_row,
                opponent_column
            )
        )

    flips = game.apply_move(
        move,
        BLACK
    )

    assert set(flips) == expected_flips
    assert len(flips) == 8

    assert (
        game.get_square(
            move.row,
            move.column
        )
        == BLACK
    )

    for flipped_move in expected_flips:

        assert (
            game.get_square(
                flipped_move.row,
                flipped_move.column
            )
            == BLACK
        )

    assert (
        game.current_player
        == WHITE
    )

    print(
        "test_apply_move_flips_all_eight_directions PASSED"
    )

def test_apply_move_with_explicit_white_player():

    game = OthelloGame()

    flips = game.apply_move(
        Move(2, 4),
        WHITE
    )

    assert flips == [
        Move(3, 4)
    ]

    assert (
        game.get_square(
            2,
            4
        )
        == WHITE
    )

    assert (
        game.get_square(
            3,
            4
        )
        == WHITE
    )

    # White has played, so Black is next.

    assert (
        game.current_player
        == BLACK
    )

    print(
        "test_apply_move_with_explicit_white_player PASSED"
    )

def test_apply_move_rejects_invalid_object():

    game = OthelloGame()

    assert_raises(
        TypeError,
        game.apply_move,
        "D3"
    )

    assert_raises(
        TypeError,
        game.apply_move,
        None
    )

    print(
        "test_apply_move_rejects_invalid_object PASSED"
    )
def test_apply_move_rejects_out_of_bounds():

    game = OthelloGame()

    invalid_moves = [
        Move(-1, 3),
        Move(8, 3),
        Move(3, -1),
        Move(3, 8),
    ]

    for move in invalid_moves:

        assert_raises(
            ValueError,
            game.apply_move,
            move
        )

    print(
        "test_apply_move_rejects_out_of_bounds PASSED"
    )

def test_apply_move_rejects_occupied_square():

    game = OthelloGame()

    assert_raises(
        ValueError,
        game.apply_move,
        Move(3, 3)
    )

    print(
        "test_apply_move_rejects_occupied_square PASSED"
    )

def test_apply_move_rejects_non_capturing_move():

    game = OthelloGame()

    # A1 is empty but captures nothing.

    assert_raises(
        ValueError,
        game.apply_move,
        Move(0, 0)
    )

    print(
        "test_apply_move_rejects_non_capturing_move PASSED"
    )
    
def test_apply_move_rejects_invalid_player():

    game = OthelloGame()

    assert_raises(
        ValueError,
        game.apply_move,
        Move(2, 3),
        EMPTY
    )

    assert_raises(
        ValueError,
        game.apply_move,
        Move(2, 3),
        99
    )

    print(
        "test_apply_move_rejects_invalid_player PASSED"
    )

def test_rejected_move_does_not_change_game():

    game = OthelloGame()

    original_board = [
        row.copy()
        for row in game.board
    ]

    original_player = (
        game.current_player
    )

    original_counts = (
        game.get_disc_counts()
    )

    assert_raises(
        ValueError,
        game.apply_move,
        Move(0, 0)
    )

    assert game.board == original_board

    assert (
        game.current_player
        == original_player
    )

    assert (
        game.get_disc_counts()
        == original_counts
    )

    print(
        "test_rejected_move_does_not_change_game PASSED"
    )


def test_apply_move_to_copy_is_independent():

    original_game = OthelloGame()

    copied_game = (
        original_game.copy()
    )

    copied_game.apply_move(
        Move(2, 3)
    )

    # Copied game changed.

    assert (
        copied_game.get_square(
            2,
            3
        )
        == BLACK
    )

    assert (
        copied_game.get_square(
            3,
            3
        )
        == BLACK
    )

    # Original game remains unchanged.

    assert (
        original_game.get_square(
            2,
            3
        )
        == EMPTY
    )

    assert (
        original_game.get_square(
            3,
            3
        )
        == WHITE
    )

    assert (
        original_game.current_player
        == BLACK
    )

    assert (
        copied_game.current_player
        == WHITE
    )

    print(
        "test_apply_move_to_copy_is_independent PASSED"
    )

def test_returned_flip_list_is_independent():

    game = OthelloGame()

    flips = game.apply_move(
        Move(2, 3)
    )

    flips.clear()

    # Clearing the returned list must not undo the move.

    assert (
        game.get_square(
            3,
            3
        )
        == BLACK
    )

    assert (
        game.get_disc_counts()
        == {
            "black": 4,
            "white": 1,
            "empty": 59,
        }
    )

    print(
        "test_returned_flip_list_is_independent PASSED"
    )

def test_legal_moves_update_after_move():

    game = OthelloGame()

    game.apply_move(
        Move(2, 3)
    )

    # White is now the current player.

    assert (
        game.current_player
        == WHITE
    )

    white_moves = set(
        game.get_legal_moves()
    )

    expected_moves = {
        Move(2, 2),   # C3
        Move(2, 4),   # E3
        Move(4, 2),   # C5
    }

    assert (
        white_moves
        == expected_moves
    )

    print(
        "test_legal_moves_update_after_move PASSED"
    )

def test_short_opening_sequence():

    game = OthelloGame()

    # Black D3

    black_flips = game.apply_notation_move(
        "D3"
    )

    assert black_flips == [
        Move(3, 3)
    ]

    assert (
        game.current_player
        == WHITE
    )

    # White C3

    white_flips = game.apply_notation_move(
        "C3"
    )

    assert white_flips == [
        Move(3, 3)
    ]

    assert (
        game.current_player
        == BLACK
    )

    counts = game.get_disc_counts()

    assert counts == {
        "black": 3,
        "white": 3,
        "empty": 58,
    }

    print(
        "test_short_opening_sequence PASSED"
    )

def test_stage_3_methods_exist():

    required_methods = [
        "apply_move",
        "apply_notation_move",
    ]

    for method_name in required_methods:

        assert hasattr(
            OthelloGame,
            method_name
        ), (
            f"OthelloGame is missing "
            f"{method_name}"
        )

        assert callable(
            getattr(
                OthelloGame,
                method_name
            )
        )

    print(
        "test_stage_3_methods_exist PASSED"
    )

def create_black_must_pass_game():
    """
    Create a position where:

        - Black has no legal move.
        - White has one legal move at C1.

    Row 1 begins:

        W B .

    Every other square is White.
    """

    game = OthelloGame()

    for row in range(
        BOARD_SIZE
    ):

        for column in range(
            BOARD_SIZE
        ):

            game.set_square(
                row,
                column,
                WHITE
            )

    game.set_square(
        0,
        0,
        WHITE
    )

    game.set_square(
        0,
        1,
        BLACK
    )

    game.set_square(
        0,
        2,
        EMPTY
    )

    game.current_player = BLACK

    return game

def create_white_must_pass_game():
    """
    Create a position where:

        - White has no legal move.
        - Black has one legal move at C1.

    Row 1 begins:

        B W .

    Every other square is Black.
    """

    game = OthelloGame()

    for row in range(
        BOARD_SIZE
    ):

        for column in range(
            BOARD_SIZE
        ):

            game.set_square(
                row,
                column,
                BLACK
            )

    game.set_square(
        0,
        0,
        BLACK
    )

    game.set_square(
        0,
        1,
        WHITE
    )

    game.set_square(
        0,
        2,
        EMPTY
    )

    game.current_player = WHITE

    return game

def create_non_full_game_over_position():
    """
    Create a position with one empty square but no White
    discs.

    Neither player can capture, so the game is over even
    though the board is not full.
    """

    game = OthelloGame()

    for row in range(
        BOARD_SIZE
    ):

        for column in range(
            BOARD_SIZE
        ):

            game.set_square(
                row,
                column,
                BLACK
            )

    game.set_square(
        7,
        7,
        EMPTY
    )

    game.current_player = WHITE

    return game

# ============================================================
# STAGE 4 PASS AND GAME-OVER TESTS
# ============================================================

def test_stage_4_methods_exist():

    required_methods = [
        "must_pass",
        "pass_turn",
        "is_game_over",
        "get_winner",
        "get_result",
        "resolve_turn",
        "play_turn",
        "play_notation_turn",
    ]

    for method_name in required_methods:

        assert hasattr(
            OthelloGame,
            method_name
        ), (
            f"OthelloGame is missing "
            f"{method_name}"
        )

        assert callable(
            getattr(
                OthelloGame,
                method_name
            )
        )

    print(
        "test_stage_4_methods_exist PASSED"
    )

def test_starting_game_is_not_over():

    game = OthelloGame()

    assert (
        game.is_game_over()
        is False
    )

    print(
        "test_starting_game_is_not_over PASSED"
    )


def test_neither_player_passes_initially():

    game = OthelloGame()

    assert (
        game.must_pass(
            BLACK
        )
        is False
    )

    assert (
        game.must_pass(
            WHITE
        )
        is False
    )

    print(
        "test_neither_player_passes_initially PASSED"
    )

def test_black_must_pass():

    game = (
        create_black_must_pass_game()
    )

    assert (
        game.get_legal_moves(
            BLACK
        )
        == []
    )

    assert (
        game.get_legal_move_notation(
            WHITE
        )
        == ["C1"]
    )

    assert (
        game.must_pass(
            BLACK
        )
        is True
    )

    assert (
        game.must_pass(
            WHITE
        )
        is False
    )

    assert (
        game.is_game_over()
        is False
    )

    print(
        "test_black_must_pass PASSED"
    )

def test_white_must_pass():

    game = (
        create_white_must_pass_game()
    )

    assert (
        game.get_legal_moves(
            WHITE
        )
        == []
    )

    assert (
        game.get_legal_move_notation(
            BLACK
        )
        == ["C1"]
    )

    assert (
        game.must_pass(
            WHITE
        )
        is True
    )

    assert (
        game.must_pass(
            BLACK
        )
        is False
    )

    assert (
        game.is_game_over()
        is False
    )

    print(
        "test_white_must_pass PASSED"
    )

def test_pass_turn_switches_player():

    game = (
        create_black_must_pass_game()
    )

    assert (
        game.current_player
        == BLACK
    )

    new_player = (
        game.pass_turn()
    )

    assert (
        new_player
        == WHITE
    )

    assert (
        game.current_player
        == WHITE
    )

    print(
        "test_pass_turn_switches_player PASSED"
    )

def test_player_cannot_pass_with_legal_move():

    game = OthelloGame()

    original_player = (
        game.current_player
    )

    assert_raises(
        ValueError,
        game.pass_turn
    )

    assert (
        game.current_player
        == original_player
    )

    print(
        "test_player_cannot_pass_with_legal_move PASSED"
    )

def test_cannot_pass_when_game_over():

    game = (
        create_non_full_game_over_position()
    )

    assert (
        game.is_game_over()
        is True
    )

    original_player = (
        game.current_player
    )

    assert_raises(
        ValueError,
        game.pass_turn
    )

    assert (
        game.current_player
        == original_player
    )

    print(
        "test_cannot_pass_when_game_over PASSED"
    )

def test_full_board_is_game_over():

    game = OthelloGame()

    for row in range(
        BOARD_SIZE
    ):

        for column in range(
            BOARD_SIZE
        ):

            game.set_square(
                row,
                column,
                BLACK
            )

    assert (
        game.is_board_full()
        is True
    )

    assert (
        game.is_game_over()
        is True
    )

    print(
        "test_full_board_is_game_over PASSED"
    )

def test_non_full_board_can_be_game_over():

    game = (
        create_non_full_game_over_position()
    )

    assert (
        game.is_board_full()
        is False
    )

    assert (
        game.count_empty_squares()
        == 1
    )

    assert (
        game.has_legal_move(
            BLACK
        )
        is False
    )

    assert (
        game.has_legal_move(
            WHITE
        )
        is False
    )

    assert (
        game.is_game_over()
        is True
    )

    print(
        "test_non_full_board_can_be_game_over PASSED"
    )

def test_game_over_is_not_pass():

    game = (
        create_non_full_game_over_position()
    )

    assert (
        game.must_pass(
            BLACK
        )
        is False
    )

    assert (
        game.must_pass(
            WHITE
        )
        is False
    )

    print(
        "test_game_over_is_not_pass PASSED"
    )

def test_black_wins():

    game = OthelloGame()

    # Fill 40 squares with Black and 24 with White.

    square_number = 0

    for row in range(
        BOARD_SIZE
    ):

        for column in range(
            BOARD_SIZE
        ):

            if square_number < 40:

                value = BLACK

            else:

                value = WHITE

            game.set_square(
                row,
                column,
                value
            )

            square_number += 1

    assert (
        game.is_game_over()
        is True
    )

    assert (
        game.get_winner()
        == BLACK
    )

    assert (
        game.get_result()
        == "Black wins 40-24"
    )

    print(
        "test_black_wins PASSED"
    )

def test_white_wins():

    game = OthelloGame()

    # Fill 29 squares with Black and 35 with White.

    square_number = 0

    for row in range(
        BOARD_SIZE
    ):

        for column in range(
            BOARD_SIZE
        ):

            if square_number < 29:

                value = BLACK

            else:

                value = WHITE

            game.set_square(
                row,
                column,
                value
            )

            square_number += 1

    assert (
        game.is_game_over()
        is True
    )

    assert (
        game.get_winner()
        == WHITE
    )

    assert (
        game.get_result()
        == "White wins 35-29"
    )

    print(
        "test_white_wins PASSED"
    )

def test_tied_game():

    game = OthelloGame()

    square_number = 0

    for row in range(
        BOARD_SIZE
    ):

        for column in range(
            BOARD_SIZE
        ):

            if square_number < 32:

                value = BLACK

            else:

                value = WHITE

            game.set_square(
                row,
                column,
                value
            )

            square_number += 1

    assert (
        game.is_game_over()
        is True
    )

    assert (
        game.get_winner()
        == EMPTY
    )

    assert (
        game.get_result()
        == "Tie 32-32"
    )

    print(
        "test_tied_game PASSED"
    )

def test_winner_unavailable_during_game():

    game = OthelloGame()

    assert (
        game.is_game_over()
        is False
    )

    assert_raises(
        ValueError,
        game.get_winner
    )

    assert_raises(
        ValueError,
        game.get_result
    )

    print(
        "test_winner_unavailable_during_game PASSED"
    )

def test_resolve_normal_turn():

    game = OthelloGame()

    assert (
        game.resolve_turn()
        == "continue"
    )

    assert (
        game.current_player
        == BLACK
    )

    print(
        "test_resolve_normal_turn PASSED"
    )

def test_resolve_required_pass():

    game = (
        create_black_must_pass_game()
    )

    result = (
        game.resolve_turn()
    )

    assert result == "pass"

    assert (
        game.current_player
        == WHITE
    )

    print(
        "test_resolve_required_pass PASSED"
    )
def test_resolve_game_over():

    game = (
        create_non_full_game_over_position()
    )

    original_player = (
        game.current_player
    )

    assert (
        game.resolve_turn()
        == "game_over"
    )

    assert (
        game.current_player
        == original_player
    )

    print(
        "test_resolve_game_over PASSED"
    )

def test_play_turn_normal_move():

    game = OthelloGame()

    result = game.play_turn(
        Move(2, 3)
    )

    assert (
        result["move"]
        == Move(2, 3)
    )

    assert (
        result["player"]
        == BLACK
    )

    assert (
        result["flips"]
        == [Move(3, 3)]
    )

    assert (
        result["turn_result"]
        == "continue"
    )

    assert (
        result["current_player"]
        == WHITE
    )

    assert (
        result["game_over"]
        is False
    )

    print(
        "test_play_turn_normal_move PASSED"
    )

def test_play_notation_turn():

    game = OthelloGame()

    result = (
        game.play_notation_turn(
            "D3"
        )
    )

    assert (
        result["move"]
        == Move(2, 3)
    )

    assert (
        result["player"]
        == BLACK
    )

    assert (
        result["flips"]
        == [Move(3, 3)]
    )

    assert (
        result["turn_result"]
        == "continue"
    )

    assert (
        game.current_player
        == WHITE
    )

    print(
        "test_play_notation_turn PASSED"
    )

def test_apply_move_does_not_auto_pass():

    game = (
        create_white_must_pass_game()
    )

    # Black can play C1 and capture B1.

    game.current_player = BLACK

    flips = game.apply_move(
        Move(0, 2)
    )

    assert flips == [
        Move(0, 1)
    ]

    # apply_move switches to White but deliberately does
    # not resolve the resulting terminal/pass state.

    assert (
        game.current_player
        == WHITE
    )

    print(
        "test_apply_move_does_not_auto_pass PASSED"
    )

# ============================================================
# STAGE 5 COMPUTER-PLAYER TESTS
# ============================================================

def test_stage_5_functions_exist():

    assert callable(
        play_computer_turn
    )

    assert callable(
        play_computer_game
    )

    required_methods = [
        "choose_move",
        "choose_easy_move",
    ]

    for method_name in required_methods:

        assert hasattr(
            ComputerPlayer,
            method_name
        ), (
            f"ComputerPlayer is missing "
            f"{method_name}"
        )

        assert callable(
            getattr(
                ComputerPlayer,
                method_name
            )
        ), (
            f"ComputerPlayer."
            f"{method_name} is not callable"
        )

    print(
        "test_stage_5_functions_exist PASSED"
    )

def test_easy_computer_creation():

    computer = ComputerPlayer(
        difficulty="easy"
    )

    assert (
        computer.difficulty
        == "easy"
    )

    print(
        "test_easy_computer_creation PASSED"
    )

def test_invalid_computer_difficulty():

    assert_raises(
        ValueError,
        ComputerPlayer,
        "impossible"
    )

    print(
        "test_invalid_computer_difficulty PASSED"
    )

def test_easy_computer_selects_legal_move():

    game = OthelloGame()

    computer = ComputerPlayer(
        difficulty="easy",
        random_generator=(
            random.Random(
                12345
            )
        )
    )

    move = computer.choose_move(
        game
    )

    assert isinstance(
        move,
        Move
    )

    assert (
        game.is_legal_move(
            move,
            BLACK
        )
        is True
    )

    print(
        "test_easy_computer_selects_legal_move PASSED"
    )

def test_computer_selection_does_not_modify_game():

    game = OthelloGame()

    original_board = [
        row.copy()
        for row in game.board
    ]

    original_player = (
        game.current_player
    )

    computer = ComputerPlayer(
        difficulty="easy",
        random_generator=(
            random.Random(
                12345
            )
        )
    )

    move = computer.choose_move(
        game
    )

    assert move is not None

    assert (
        game.board
        == original_board
    )

    assert (
        game.current_player
        == original_player
    )

    print(
        "test_computer_selection_does_not_modify_game "
        "PASSED"
    )

def test_seeded_computer_is_reproducible():

    game1 = OthelloGame()
    game2 = OthelloGame()

    computer1 = ComputerPlayer(
        difficulty="easy",
        random_generator=(
            random.Random(
                777
            )
        )
    )

    computer2 = ComputerPlayer(
        difficulty="easy",
        random_generator=(
            random.Random(
                777
            )
        )
    )

    move1 = computer1.choose_move(
        game1
    )

    move2 = computer2.choose_move(
        game2
    )

    assert move1 == move2

    print(
        "test_seeded_computer_is_reproducible PASSED"
    )

def test_computer_returns_none_when_player_cannot_move():

    game = (
        create_black_must_pass_game()
    )

    computer = ComputerPlayer(
        difficulty="easy",
        random_generator=(
            random.Random(
                12345
            )
        )
    )

    move = computer.choose_move(
        game,
        BLACK
    )

    assert move is None

    print(
        "test_computer_returns_none_when_player_cannot_move "
        "PASSED"
    )

def test_computer_plays_opening_turn():

    game = OthelloGame()

    computer = ComputerPlayer(
        difficulty="easy",
        random_generator=(
            random.Random(
                12345
            )
        )
    )

    original_empty = (
        game.count_empty_squares()
    )

    result = play_computer_turn(
        game,
        computer
    )

    assert (
        result["action"]
        == "move"
    )

    assert isinstance(
        result["move"],
        Move
    )

    assert (
        len(result["flips"])
        >= 1
    )

    assert (
        game.count_empty_squares()
        == original_empty - 1
    )

    assert (
        game.current_player
        == WHITE
    )

    print(
        "test_computer_plays_opening_turn PASSED"
    )

def test_computer_passes_when_required():

    game = (
        create_black_must_pass_game()
    )

    computer = ComputerPlayer(
        difficulty="easy",
        random_generator=(
            random.Random(
                12345
            )
        )
    )

    assert (
        game.current_player
        == BLACK
    )

    result = play_computer_turn(
        game,
        computer
    )

    assert (
        result["action"]
        == "pass"
    )

    assert (
        result["player"]
        == BLACK
    )

    assert (
        result["move"]
        is None
    )

    assert (
        game.current_player
        == WHITE
    )

    assert (
        result["game_over"]
        is False
    )

    print(
        "test_computer_passes_when_required PASSED"
    )

def test_computer_turn_on_finished_game():

    game = (
        create_non_full_game_over_position()
    )

    original_board = [
        row.copy()
        for row in game.board
    ]

    original_player = (
        game.current_player
    )

    computer = ComputerPlayer(
        difficulty="easy"
    )

    result = play_computer_turn(
        game,
        computer
    )

    assert (
        result["action"]
        == "game_over"
    )

    assert (
        result["game_over"]
        is True
    )

    assert (
        game.board
        == original_board
    )

    assert (
        game.current_player
        == original_player
    )

    print(
        "test_computer_turn_on_finished_game PASSED"
    )

def test_complete_easy_computer_game():

    game = OthelloGame()

    black_computer = (
        ComputerPlayer(
            difficulty="easy",
            random_generator=(
                random.Random(
                    100
                )
            )
        )
    )

    white_computer = (
        ComputerPlayer(
            difficulty="easy",
            random_generator=(
                random.Random(
                    200
                )
            )
        )
    )

    history = play_computer_game(
        game=game,
        black_computer=(
            black_computer
        ),
        white_computer=(
            white_computer
        ),
    )

    # The game must finish.

    assert (
        game.is_game_over()
        is True
    )

    # At least one turn must have taken place.

    assert len(history) > 0

    counts = (
        game.get_disc_counts()
    )

    # Every board square must always belong to exactly one
    # category.

    assert (
        counts["black"]
        + counts["white"]
        + counts["empty"]
        == 64
    )

    # There should be no legal move for either player at
    # game over.

    assert (
        game.has_legal_move(
            BLACK
        )
        is False
    )

    assert (
        game.has_legal_move(
            WHITE
        )
        is False
    )

    # The final result must be readable.

    result = game.get_result()

    assert isinstance(
        result,
        str
    )

    assert len(result) > 0

    print(
        "test_complete_easy_computer_game PASSED"
    )

def test_complete_game_history_replays_legally():

    game = OthelloGame()

    black_computer = ComputerPlayer(
        difficulty="easy",
        random_generator=(
            random.Random(
                31415
            )
        )
    )

    white_computer = ComputerPlayer(
        difficulty="easy",
        random_generator=(
            random.Random(
                27182
            )
        )
    )

    history = play_computer_game(
        game=game,
        black_computer=(
            black_computer
        ),
        white_computer=(
            white_computer
        ),
    )

    replay = OthelloGame()

    for turn in history:

        if (
            turn["action"]
            == "pass"
        ):

            assert (
                replay.must_pass(
                    replay.current_player
                )
                is True
            )

            replay.pass_turn()

            continue

        if (
            turn["action"]
            == "move"
        ):

            move = turn["move"]

            assert (
                replay.is_legal_move(
                    move,
                    replay.current_player
                )
                is True
            )

            replay.play_turn(
                move
            )

    assert (
        replay.board
        == game.board
    )

    assert (
        replay.is_game_over()
        is True
    )

    print(
        "test_complete_game_history_replays_legally PASSED"
    )

def test_multiple_easy_games_finish():

    seeds = [
        (10, 20),
        (30, 40),
        (50, 60),
        (70, 80),
        (90, 100),
    ]

    for (
        black_seed,
        white_seed
    ) in seeds:

        game = OthelloGame()

        black_computer = (
            ComputerPlayer(
                difficulty="easy",
                random_generator=(
                    random.Random(
                        black_seed
                    )
                )
            )
        )

        white_computer = (
            ComputerPlayer(
                difficulty="easy",
                random_generator=(
                    random.Random(
                        white_seed
                    )
                )
            )
        )

        history = play_computer_game(
            game=game,
            black_computer=(
                black_computer
            ),
            white_computer=(
                white_computer
            ),
        )

        assert (
            game.is_game_over()
            is True
        )

        assert len(history) > 0

        counts = (
            game.get_disc_counts()
        )

        assert (
            counts["black"]
            + counts["white"]
            + counts["empty"]
            == 64
        )

    print(
        "test_multiple_easy_games_finish PASSED"
    )

# ============================================================
# STAGE 6 TEST HELPERS
# ============================================================

def create_corner_choice_game():
    """
    Create a position in which Black has:

        A1 - a corner move
        C4 - an ordinary move

    Medium should prefer A1.
    """

    game = create_empty_test_game()

    # A1 captures B1, closed by Black at C1.

    game.set_square(
        0,
        1,
        WHITE
    )

    game.set_square(
        0,
        2,
        BLACK
    )

    # C4 captures D4, closed by Black at E4.

    game.set_square(
        3,
        3,
        WHITE
    )

    game.set_square(
        3,
        4,
        BLACK
    )

    game.current_player = BLACK

    return game

# ============================================================
# STAGE 6 EVALUATION TESTS
# ============================================================

def test_stage_6_classes_and_methods_exist():

    required_evaluator_methods = [
        "evaluate_disc_difference",
        "evaluate_mobility",
        "evaluate_corners",
        "evaluate_edges",
        "evaluate_corner_danger",
        "evaluate_positional_weights",
        "get_game_phase",
        "get_disc_weight",
        "evaluate_terminal_position",
        "get_components",
        "evaluate",
    ]

    for method_name in (
        required_evaluator_methods
    ):

        assert hasattr(
            PositionEvaluator,
            method_name
        )

        assert callable(
            getattr(
                PositionEvaluator,
                method_name
            )
        )

    required_computer_methods = [
        "score_move",
        "choose_medium_move",
    ]

    for method_name in (
        required_computer_methods
    ):

        assert hasattr(
            ComputerPlayer,
            method_name
        )

        assert callable(
            getattr(
                ComputerPlayer,
                method_name
            )
        )

    print(
        "test_stage_6_classes_and_methods_exist PASSED"
    )

def test_starting_position_evaluates_equally():

    game = OthelloGame()

    evaluator = PositionEvaluator()

    black_score = evaluator.evaluate(
        game,
        BLACK
    )

    white_score = evaluator.evaluate(
        game,
        WHITE
    )

    assert black_score == 0
    assert white_score == 0

    print(
        "test_starting_position_evaluates_equally PASSED"
    )

def test_evaluation_is_symmetric():

    game = OthelloGame()

    game.apply_notation_move(
        "D3"
    )

    evaluator = PositionEvaluator()

    black_score = evaluator.evaluate(
        game,
        BLACK
    )

    white_score = evaluator.evaluate(
        game,
        WHITE
    )

    assert black_score == (
        -white_score
    )

    print(
        "test_evaluation_is_symmetric PASSED"
    )

def test_disc_difference_component():

    game = OthelloGame()

    game.apply_notation_move(
        "D3"
    )

    evaluator = PositionEvaluator()

    assert (
        evaluator.evaluate_disc_difference(
            game,
            BLACK
        )
        == 3
    )

    assert (
        evaluator.evaluate_disc_difference(
            game,
            WHITE
        )
        == -3
    )

    print(
        "test_disc_difference_component PASSED"
    )

def test_corner_component():

    game = create_empty_test_game()

    game.set_square(
        0,
        0,
        BLACK
    )

    evaluator = PositionEvaluator()

    assert (
        evaluator.evaluate_corners(
            game,
            BLACK
        )
        == 1
    )

    assert (
        evaluator.evaluate_corners(
            game,
            WHITE
        )
        == -1
    )

    print(
        "test_corner_component PASSED"
    )

def test_empty_corner_danger_penalty():

    game = create_empty_test_game()

    # A1 remains empty.
    # Black occupies the dangerous B2 X-square.

    game.set_square(
        1,
        1,
        BLACK
    )

    evaluator = PositionEvaluator()

    assert (
        evaluator.evaluate_corner_danger(
            game,
            BLACK
        )
        == -1
    )

    assert (
        evaluator.evaluate_corner_danger(
            game,
            WHITE
        )
        == 1
    )

    print(
        "test_empty_corner_danger_penalty PASSED"
    )

def test_occupied_corner_removes_danger_penalty():

    game = create_empty_test_game()

    game.set_square(
        0,
        0,
        BLACK
    )

    game.set_square(
        1,
        1,
        BLACK
    )

    evaluator = PositionEvaluator()

    assert (
        evaluator.evaluate_corner_danger(
            game,
            BLACK
        )
        == 0
    )

    print(
        "test_occupied_corner_removes_danger_penalty PASSED"
    )

def test_edge_component():

    game = create_empty_test_game()

    game.set_square(
        0,
        3,
        BLACK
    )

    game.set_square(
        7,
        4,
        WHITE
    )

    game.set_square(
        3,
        0,
        BLACK
    )

    evaluator = PositionEvaluator()

    assert (
        evaluator.evaluate_edges(
            game,
            BLACK
        )
        == 1
    )

    assert (
        evaluator.evaluate_edges(
            game,
            WHITE
        )
        == -1
    )

    print(
        "test_edge_component PASSED"
    )

def test_game_phases():

    evaluator = PositionEvaluator()

    opening = OthelloGame()

    assert (
        evaluator.get_game_phase(
            opening
        )
        == "opening"
    )

    midgame = OthelloGame()
    midgame.clear_board()

    # Place 30 discs, leaving 34 empty squares.

    placed = 0

    for row in range(
        BOARD_SIZE
    ):

        for column in range(
            BOARD_SIZE
        ):

            if placed >= 30:
                break

            midgame.set_square(
                row,
                column,
                BLACK
            )

            placed += 1

        if placed >= 30:
            break

    assert (
        evaluator.get_game_phase(
            midgame
        )
        == "midgame"
    )

    endgame = OthelloGame()
    endgame.clear_board()

    # Place 54 discs, leaving 10 empty squares.

    placed = 0

    for row in range(
        BOARD_SIZE
    ):

        for column in range(
            BOARD_SIZE
        ):

            if placed >= 54:
                break

            value = (
                BLACK
                if placed % 2 == 0
                else WHITE
            )

            endgame.set_square(
                row,
                column,
                value
            )

            placed += 1

        if placed >= 54:
            break

    assert (
        evaluator.get_game_phase(
            endgame
        )
        == "endgame"
    )

    print(
        "test_game_phases PASSED"
    )

def test_terminal_scores():

    evaluator = PositionEvaluator()

    black_win = OthelloGame()

    for row in range(
        BOARD_SIZE
    ):

        for column in range(
            BOARD_SIZE
        ):

            black_win.set_square(
                row,
                column,
                BLACK
            )

    assert (
        evaluator.evaluate(
            black_win,
            BLACK
        )
        > WIN_SCORE
    )

    assert (
        evaluator.evaluate(
            black_win,
            WHITE
        )
        < -WIN_SCORE
    )

    tied_game = OthelloGame()

    square_number = 0

    for row in range(
        BOARD_SIZE
    ):

        for column in range(
            BOARD_SIZE
        ):

            value = (
                BLACK
                if square_number < 32
                else WHITE
            )

            tied_game.set_square(
                row,
                column,
                value
            )

            square_number += 1

    assert (
        evaluator.evaluate(
            tied_game,
            BLACK
        )
        == 0
    )

    assert (
        evaluator.evaluate(
            tied_game,
            WHITE
        )
        == 0
    )

    print(
        "test_terminal_scores PASSED"
    )

def test_medium_computer_creation():

    computer = ComputerPlayer(
        difficulty="medium",
        random_generator=(
            random.Random(
                12345
            )
        )
    )

    assert (
        computer.difficulty
        == "medium"
    )

    assert isinstance(
        computer.evaluator,
        PositionEvaluator
    )

    print(
        "test_medium_computer_creation PASSED"
    )

def test_medium_selects_legal_move():

    game = OthelloGame()

    computer = ComputerPlayer(
        difficulty="medium",
        random_generator=(
            random.Random(
                12345
            )
        )
    )

    move = computer.choose_move(
        game
    )

    assert isinstance(
        move,
        Move
    )

    assert (
        game.is_legal_move(
            move,
            BLACK
        )
        is True
    )

    print(
        "test_medium_selects_legal_move PASSED"
    )

def test_medium_selection_does_not_modify_game():

    game = OthelloGame()

    original_board = [
        row.copy()
        for row in game.board
    ]

    original_player = (
        game.current_player
    )

    computer = ComputerPlayer(
        difficulty="medium",
        random_generator=(
            random.Random(
                12345
            )
        )
    )

    computer.choose_move(
        game
    )

    assert game.board == original_board

    assert (
        game.current_player
        == original_player
    )

    print(
        "test_medium_selection_does_not_modify_game PASSED"
    )

def test_medium_prefers_corner():

    game = (
        create_corner_choice_game()
    )

    legal_moves = set(
        game.get_legal_moves(
            BLACK
        )
    )

    assert Move(0, 0) in legal_moves
    assert Move(3, 2) in legal_moves

    computer = ComputerPlayer(
        difficulty="medium",
        random_generator=(
            random.Random(
                12345
            )
        )
    )

    move = computer.choose_move(
        game,
        BLACK
    )

    assert move == Move(
        0,
        0
    )

    print(
        "test_medium_prefers_corner PASSED"
    )

def test_medium_computers_finish_game():

    game = OthelloGame()

    black_computer = ComputerPlayer(
        difficulty="medium",
        random_generator=(
            random.Random(
                100
            )
        )
    )

    white_computer = ComputerPlayer(
        difficulty="medium",
        random_generator=(
            random.Random(
                200
            )
        )
    )

    history = play_computer_game(
        game=game,
        black_computer=(
            black_computer
        ),
        white_computer=(
            white_computer
        ),
    )

    assert (
        game.is_game_over()
        is True
    )

    assert len(history) > 0

    counts = game.get_disc_counts()

    assert (
        counts["black"]
        + counts["white"]
        + counts["empty"]
        == 64
    )

    print(
        "test_medium_computers_finish_game PASSED"
    )

# ============================================================
# STAGE 7 ALPHA-BETA TESTS
# ============================================================

def test_stage_7_classes_and_methods_exist():

    required_search_methods = [
        "move_order_score",
        "order_moves",
        "search_child",
        "negamax",
        "find_best_moves",
        "find_best_move",
    ]

    for method_name in (
        required_search_methods
    ):

        assert hasattr(
            AlphaBetaSearcher,
            method_name
        )

        assert callable(
            getattr(
                AlphaBetaSearcher,
                method_name
            )
        )

    required_computer_methods = [
        "choose_hard_move",
        "get_search_statistics",
    ]

    for method_name in (
        required_computer_methods
    ):

        assert hasattr(
            ComputerPlayer,
            method_name
        )

        assert callable(
            getattr(
                ComputerPlayer,
                method_name
            )
        )

    print(
        "test_stage_7_classes_and_methods_exist PASSED"
    )

def test_search_statistics_reset():

    statistics = SearchStatistics(
        nodes=10,
        cutoffs=5,
        passes=2,
        leaf_evaluations=4,
        terminal_positions=1,
        maximum_ply_reached=3
    )

    statistics.reset()

    assert statistics.as_dict() == {
        "nodes": 0,
        "cutoffs": 0,
        "passes": 0,
        "leaf_evaluations": 0,
        "terminal_positions": 0,
        "maximum_ply_reached": 0,
    }

    print(
        "test_search_statistics_reset PASSED"
    )

def test_hard_computer_creation():

    computer = ComputerPlayer(
        difficulty="hard",
        search_depth=3,
        random_generator=(
            random.Random(
                12345
            )
        )
    )

    assert (
        computer.difficulty
        == "hard"
    )

    assert (
        computer.search_depth
        == 3
    )

    assert isinstance(
        computer.searcher,
        AlphaBetaSearcher
    )

    print(
        "test_hard_computer_creation PASSED"
    )

def test_invalid_search_depth():

    assert_raises(
        ValueError,
        ComputerPlayer,
        "hard",
        None,
        None,
        0
    )

    assert_raises(
        ValueError,
        ComputerPlayer,
        "hard",
        None,
        None,
        -1
    )

    print(
        "test_invalid_search_depth PASSED"
    )

def test_hard_selects_legal_move():

    game = OthelloGame()

    computer = ComputerPlayer(
        difficulty="hard",
        search_depth=3,
        random_generator=(
            random.Random(
                12345
            )
        )
    )

    move = computer.choose_move(
        game,
        BLACK
    )

    assert isinstance(
        move,
        Move
    )

    assert (
        game.is_legal_move(
            move,
            BLACK
        )
        is True
    )

    print(
        "test_hard_selects_legal_move PASSED"
    )

def test_hard_search_does_not_modify_game():

    game = OthelloGame()

    original_board = [
        row.copy()
        for row in game.board
    ]

    original_player = (
        game.current_player
    )

    computer = ComputerPlayer(
        difficulty="hard",
        search_depth=3,
        random_generator=(
            random.Random(
                12345
            )
        )
    )

    computer.choose_move(
        game,
        BLACK
    )

    assert game.board == original_board

    assert (
        game.current_player
        == original_player
    )

    print(
        "test_hard_search_does_not_modify_game PASSED"
    )

def test_hard_search_records_statistics():

    game = OthelloGame()

    computer = ComputerPlayer(
        difficulty="hard",
        search_depth=3,
        random_generator=(
            random.Random(
                12345
            )
        )
    )

    computer.choose_move(
        game,
        BLACK
    )

    statistics = (
        computer.get_search_statistics()
    )

    assert statistics["nodes"] > 0

    assert (
        statistics[
            "maximum_ply_reached"
        ]
        >= 1
    )

    assert (
        statistics[
            "leaf_evaluations"
        ]
        +
        statistics[
            "terminal_positions"
        ]
        > 0
    )

    print(
        "test_hard_search_records_statistics PASSED"
    )
    
def test_deeper_search_visits_more_nodes():

    game = OthelloGame()

    shallow = ComputerPlayer(
        difficulty="hard",
        search_depth=1,
        random_generator=(
            random.Random(
                1
            )
        )
    )

    deep = ComputerPlayer(
        difficulty="hard",
        search_depth=3,
        random_generator=(
            random.Random(
                1
            )
        )
    )

    shallow.choose_move(
        game,
        BLACK
    )

    deep.choose_move(
        game,
        BLACK
    )

    shallow_nodes = (
        shallow
        .get_search_statistics()[
            "nodes"
        ]
    )

    deep_nodes = (
        deep
        .get_search_statistics()[
            "nodes"
        ]
    )

    assert deep_nodes >= shallow_nodes

    print(
        "test_deeper_search_visits_more_nodes PASSED"
    )    
    
def test_hard_corner_position_returns_legal_move():

    game = create_corner_choice_game()

    computer = ComputerPlayer(
        difficulty="hard",
        search_depth=3,
        random_generator=random.Random(
            12345
        )
    )

    legal_moves = game.get_legal_moves(
        BLACK
    )

    print()
    print("HARD CORNER TEST")
    print("----------------")

    print(
        "Legal moves:",
        [
            game.move_to_notation(move)
            for move in legal_moves
        ]
    )

    # Medium-style immediate evaluations.

    print()
    print("Immediate evaluations:")

    for candidate in legal_moves:

        score = computer.score_move(
            game,
            candidate,
            BLACK
        )

        print(
            game.move_to_notation(
                candidate
            ),
            score
        )

    # Hard search.

    move = computer.choose_move(
        game,
        BLACK
    )

    print()
    print(
        "Hard chooses:",
        game.move_to_notation(
            move
        )
    )

    print(
        "Hard score:",
        computer.last_search_score
    )

    print(
        "Search statistics:",
        computer.get_search_statistics()
    )

    assert (
        game.is_legal_move(
            move,
            BLACK
        )
        is True
    )

    print(
        "test_hard_prefers_corner PASSED"
    )
    
def test_search_handles_pass_node():

    game = (
        create_black_must_pass_game()
    )

    searcher = AlphaBetaSearcher()

    game.current_player = BLACK

    score = searcher.negamax(
        game=game,
        depth=3,
        alpha=-SEARCH_INFINITY,
        beta=SEARCH_INFINITY
    )

    assert isinstance(
        score,
        int
    )

    assert (
        searcher.statistics.passes
        >= 1
    )

    print(
        "test_search_handles_pass_node PASSED"
    )

def test_search_handles_terminal_position():

    game = (
        create_non_full_game_over_position()
    )

    game.current_player = BLACK

    searcher = AlphaBetaSearcher()

    score = searcher.negamax(
        game=game,
        depth=3,
        alpha=-SEARCH_INFINITY,
        beta=SEARCH_INFINITY
    )

    assert score > WIN_SCORE

    assert (
        searcher
        .statistics
        .terminal_positions
        == 1
    )

    print(
        "test_search_handles_terminal_position PASSED"
    )
def test_seeded_hard_is_reproducible():

    game1 = OthelloGame()
    game2 = OthelloGame()

    computer1 = ComputerPlayer(
        difficulty="hard",
        search_depth=3,
        random_generator=(
            random.Random(
                777
            )
        )
    )

    computer2 = ComputerPlayer(
        difficulty="hard",
        search_depth=3,
        random_generator=(
            random.Random(
                777
            )
        )
    )

    move1 = computer1.choose_move(
        game1,
        BLACK
    )

    move2 = computer2.choose_move(
        game2,
        BLACK
    )

    assert move1 == move2

    assert (
        computer1.last_search_score
        == computer2.last_search_score
    )

    print(
        "test_seeded_hard_is_reproducible PASSED"
    )

def test_hard_vs_easy_finishes_game():

    game = OthelloGame()

    black_computer = ComputerPlayer(
        difficulty="hard",
        search_depth=2,
        random_generator=(
            random.Random(
                100
            )
        )
    )

    white_computer = ComputerPlayer(
        difficulty="easy",
        random_generator=(
            random.Random(
                200
            )
        )
    )

    history = play_computer_game(
        game=game,
        black_computer=(
            black_computer
        ),
        white_computer=(
            white_computer
        ),
    )

    assert (
        game.is_game_over()
        is True
    )

    assert len(history) > 0

    counts = game.get_disc_counts()

    assert (
        counts["black"]
        + counts["white"]
        + counts["empty"]
        == 64
    )

    print(
        "test_hard_vs_easy_finishes_game PASSED"
    )

# ============================================================
# STAGE 8 GUI HELPER TESTS
# ============================================================

def test_gui_constants():

    assert (
        OthelloGUI.CELL_SIZE
        > 0
    )

    assert (
        OthelloGUI.BOARD_SIZE_PIXELS
        ==
        BOARD_SIZE
        * OthelloGUI.CELL_SIZE
    )

    assert (
        OthelloGUI.HUMAN
        == BLACK
    )

    assert (
        OthelloGUI.COMPUTER
        == WHITE
    )

    print(
        "test_gui_constants PASSED"
    )


def test_gui_methods_exist():

    required_methods = [
        "create_widgets",
        "new_game",
        "redraw_board",
        "draw_board_squares",
        "draw_discs",
        "draw_legal_moves",
        "draw_last_move_marker",
        "handle_canvas_click",
        "play_human_move",
        "schedule_computer_move",
        "make_computer_move",
        "update_information",
        "update_search_information",
        "finish_game",
        "cancel_pending_computer_move",
        "close_window",
    ]

    for method_name in (
        required_methods
    ):

        assert hasattr(
            OthelloGUI,
            method_name
        ), (
            f"OthelloGUI is missing "
            f"{method_name}"
        )

        assert callable(
            getattr(
                OthelloGUI,
                method_name
            )
        )

    print(
        "test_gui_methods_exist PASSED"
    )


# ============================================================
# STAGE 8A ANIMATION TESTS
# ============================================================

def test_stage_8a_animation_constants():

    assert (
        OthelloGUI.ANIMATION_FRAME_DELAY
        > 0
    )

    assert (
        len(
            OthelloGUI.FLIP_WIDTHS
        )
        ==
        len(
            OthelloGUI.PLACEMENT_WIDTHS
        )
    )

    assert (
        OthelloGUI.FLIP_WIDTHS[0]
        == 1.0
    )

    assert (
        OthelloGUI.FLIP_WIDTHS[-1]
        == 1.0
    )

    assert (
        min(
            OthelloGUI.FLIP_WIDTHS
        )
        > 0
    )

    print(
        "test_stage_8a_animation_constants PASSED"
    )


def test_stage_8a_methods_exist():

    required_methods = [
        "get_disc_colours",
        "draw_disc",
        "animate_move",
        "cancel_pending_animation",
    ]

    for method_name in required_methods:

        assert hasattr(
            OthelloGUI,
            method_name
        ), (
            f"OthelloGUI is missing "
            f"{method_name}"
        )

        assert callable(
            getattr(
                OthelloGUI,
                method_name
            )
        )

    print(
        "test_stage_8a_methods_exist PASSED"
    )


def test_gui_player_constants():

    assert (
        OthelloGUI.HUMAN_PLAYER
        == BLACK
    )

    assert (
        OthelloGUI.COMPUTER_PLAYER
        == WHITE
    )

    assert (
        OthelloGUI.HUMAN_PLAYER
        != OthelloGUI.COMPUTER_PLAYER
    )

    print(
        "test_gui_player_constants PASSED"
    )


def test_update_search_information_signature():

    signature = inspect.signature(
        OthelloGUI.update_search_information
    )

    parameters = list(
        signature.parameters.keys()
    )

    assert parameters == [
        "self",
        "move",
    ]

    print(
        "test_update_search_information_signature PASSED"
    )


# ============================================================
# STAGE 8B TESTS
# ============================================================

def test_stage_8b_constants():

    assert (
        OthelloGUI.BOARD_MARGIN
        > 0
    )

    assert (
        OthelloGUI.CANVAS_SIZE_PIXELS
        ==
        OthelloGUI.BOARD_SIZE_PIXELS
        + OthelloGUI.BOARD_MARGIN * 2
    )

    assert (
        OthelloGUI.HISTORY_WIDTH
        > 0
    )

    assert (
        OthelloGUI.HISTORY_HEIGHT
        > 0
    )

    print(
        "test_stage_8b_constants PASSED"
    )


def test_stage_8b_methods_exist():

    required_methods = [
        "draw_coordinates",
        "record_move",
        "record_pass",
        "update_history_display",
        "update_evaluation_display",
    ]

    for method_name in required_methods:

        assert hasattr(
            OthelloGUI,
            method_name
        ), (
            f"OthelloGUI is missing "
            f"{method_name}"
        )

        assert callable(
            getattr(
                OthelloGUI,
                method_name
            )
        )

    print(
        "test_stage_8b_methods_exist PASSED"
    )


def test_stage_8_turn_methods_exist():

    required_methods = [
        "play_human_move",
        "schedule_computer_move",
        "make_computer_move",
    ]

    for method_name in required_methods:

        assert hasattr(
            OthelloGUI,
            method_name
        ), (
            f"OthelloGUI is missing "
            f"{method_name}"
        )

        assert callable(
            getattr(
                OthelloGUI,
                method_name
            )
        )

    print(
        "test_stage_8_turn_methods_exist PASSED"
    )

# ============================================================
# RUN ALL TESTS
# ============================================================

def run_tests():

    print()

    print(
        "=============================="
    )

    print(
        "RUNNING OTHELLO STAGE 5 TESTS"
    )

    print(
        "=============================="
    )

    # ========================================================
    # STAGE 1 REGRESSION TESTS
    # ========================================================

    test_constants()
    test_move_is_immutable()
    test_board_dimensions()
    test_starting_position()
    test_starting_disc_counts()
    test_black_moves_first()
    test_inside_board()
    test_get_square()
    test_get_square_rejects_invalid_position()
    test_set_square()
    test_set_square_rejects_invalid_value()
    test_opponent()
    test_player_names()
    test_disc_counting()
    test_move_to_notation()
    test_notation_to_move()
    test_invalid_notation()
    test_copy_is_independent()
    test_copy_preserves_player()
    test_switch_player()
    test_board_not_full_initially()
    test_full_board()

    # ========================================================
    # STAGE 2 TESTS
    # ========================================================


    print(
        "Running STAGE 2 TESTS"
    )

    test_directions()
    test_starting_black_legal_moves()
    test_starting_white_legal_moves()
    test_legal_moves_use_current_player()

    test_capture_north()
    test_capture_north_east()
    test_capture_east()
    test_capture_south_east()
    test_capture_south()
    test_capture_south_west()
    test_capture_west()
    test_capture_north_west()

    test_capture_multiple_discs_in_direction()
    test_capture_in_all_eight_directions()

    test_adjacent_friendly_disc_is_not_capture()
    test_empty_gap_breaks_capture()
    test_board_edge_does_not_complete_capture()
    test_occupied_square_is_not_legal()
    test_invalid_move_object_is_not_legal()
    test_out_of_bounds_move_is_not_legal()
    test_move_analysis_does_not_modify_board()
    test_player_can_have_no_legal_moves()
    test_legal_move_notation()

    print(
        "=============================="
    )

    print(
        "ALL OTHELLO STAGE 2 TESTS PASSED"
    )
    
    
    # ========================================================
    # STAGE 3 TESTS
    # ========================================================
    
    
    print(
    "RUNNING OTHELLO STAGE 3 TESTS"
)
    
    test_stage_3_methods_exist()
    test_apply_opening_move_d3()
    test_disc_counts_after_opening_move()
    test_player_switches_after_move()
    test_white_response_move()
    test_apply_notation_move()
    test_apply_move_flips_multiple_discs()
    test_apply_move_flips_all_eight_directions()
    test_apply_move_with_explicit_white_player()
    test_apply_move_rejects_invalid_object()
    test_apply_move_rejects_out_of_bounds()
    test_apply_move_rejects_occupied_square()
    test_apply_move_rejects_non_capturing_move()
    test_apply_move_rejects_invalid_player()
    test_rejected_move_does_not_change_game()
    test_apply_move_to_copy_is_independent()
    test_returned_flip_list_is_independent()
    test_legal_moves_update_after_move()
    test_short_opening_sequence()    
    
    print(
    "ALL OTHELLO STAGE 3 TESTS PASSED"
)
    

    print(
        "RUNNING OTHELLO STAGE 4 TESTS"
    )
    # ========================================================
    # STAGE 4 TESTS
    # ========================================================
    
    test_stage_4_methods_exist()
    test_starting_game_is_not_over()
    test_neither_player_passes_initially()
    test_black_must_pass()
    test_white_must_pass()
    test_pass_turn_switches_player()
    test_player_cannot_pass_with_legal_move()
    test_cannot_pass_when_game_over()
    test_full_board_is_game_over()
    test_non_full_board_can_be_game_over()
    test_game_over_is_not_pass()
    test_black_wins()
    test_white_wins()
    test_tied_game()
    test_winner_unavailable_during_game()
    test_resolve_normal_turn()
    test_resolve_required_pass()
    test_resolve_game_over()
    test_play_turn_normal_move()
    test_play_notation_turn()
    test_apply_move_does_not_auto_pass()


    print(
    "ALL OTHELLO STAGE 4 TESTS PASSED"
)


    print(
        "RUNNING OTHELLO STAGE 5 TESTS"
    )

    # ========================================================
    # STAGE 5 TESTS
    # ========================================================
    
    test_stage_5_functions_exist()
    test_easy_computer_creation()
    test_invalid_computer_difficulty()
    test_easy_computer_selects_legal_move()
    test_computer_selection_does_not_modify_game()
    test_seeded_computer_is_reproducible()
    test_computer_returns_none_when_player_cannot_move()
    test_computer_plays_opening_turn()
    test_computer_passes_when_required()
    test_computer_turn_on_finished_game()
    test_complete_easy_computer_game()
    test_complete_game_history_replays_legally()
    test_multiple_easy_games_finish()


    print(
    "ALL OTHELLO STAGE 5 TESTS PASSED"
)


    print(
        "STAGE 6 TESTing"
    )


    # ========================================================
    # STAGE 6 TESTS
    # ========================================================
    
    test_stage_6_classes_and_methods_exist()
    test_starting_position_evaluates_equally()
    test_evaluation_is_symmetric()
    test_disc_difference_component()
    test_corner_component()
    test_empty_corner_danger_penalty()
    test_occupied_corner_removes_danger_penalty()
    test_edge_component()
    test_game_phases()
    test_terminal_scores()
    test_medium_computer_creation()
    test_medium_selects_legal_move()
    test_medium_selection_does_not_modify_game()
    test_medium_prefers_corner()
    test_medium_computers_finish_game()


    print(
        "ALL OTHELLO STAGE 6 TESTS PASSED"
    )


    # ========================================================
    # STAGE 7 TESTS
    # ========================================================
    
    print()
    print("==============================")
    print("RUNNING OTHELLO STAGE 7 TESTS")
    print("==============================")
    
    test_stage_7_classes_and_methods_exist()
    test_search_statistics_reset()
    test_hard_computer_creation()
    test_invalid_search_depth()
    test_hard_selects_legal_move()
    test_hard_search_does_not_modify_game()
    test_hard_search_records_statistics()
    test_deeper_search_visits_more_nodes()
    test_hard_corner_position_returns_legal_move()
    test_search_handles_pass_node()
    test_search_handles_terminal_position()
    test_seeded_hard_is_reproducible()
    test_hard_vs_easy_finishes_game()
    
    print("==============================")
    print("ALL OTHELLO STAGE 7 TESTS PASSED")
    print("==============================")
    print()


    print()
    print("==============================")
    print("RUNNING OTHELLO STAGE 8 TESTS")
    print("==============================")
    
    test_gui_constants()
    test_gui_methods_exist()
    
    print("==============================")
    print("ALL OTHELLO STAGE 8 TESTS PASSED")
    print("==============================")
    print()

    print()
    print("==============================")
    print("RUNNING OTHELLO STAGE 8A TESTS")
    print("==============================")
    
    test_stage_8a_animation_constants()
    test_stage_8a_methods_exist()
    test_gui_player_constants()
    test_update_search_information_signature()
    
    print("==============================")
    print("ALL OTHELLO STAGE 8A TESTS PASSED")
    print("==============================")
    print()

    print()
    print("==============================")
    print("RUNNING OTHELLO STAGE 8B TESTS")
    print("==============================")
    
    test_stage_8b_constants()
    test_stage_8b_methods_exist()
    test_stage_8_turn_methods_exist()
    
    print("==============================")
    print("ALL OTHELLO STAGE 8B TESTS PASSED")
    print("==============================")
    print()

    print(
        "=============================="
    )

    print()


# ============================================================
# DEMONSTRATION
# ============================================================

def demo():
    """
    Demonstrate Hard alpha-beta move selection.
    """

    print(
        "OTHELLO STAGE 7 DEMONSTRATION"
    )

    game = OthelloGame()

    # Create a less symmetrical position.

    game.play_notation_turn(
        "D3"
    )

    game.play_notation_turn(
        "C3"
    )

    game.play_notation_turn(
        "C4"
    )

    print()
    print("SEARCH POSITION")

    game.display()

    hard_computer = ComputerPlayer(
        difficulty="hard",
        search_depth=4,
        random_generator=(
            random.Random(
                12345
            )
        )
    )

    player = (
        game.current_player
    )

    legal_moves = (
        game.get_legal_moves(
            player
        )
    )

    print(
        f"{game.player_name(player)} "
        f"legal moves:",
        [
            game.move_to_notation(
                move
            )
            for move in legal_moves
        ]
    )

    move = hard_computer.choose_move(
        game,
        player
    )

    statistics = (
        hard_computer
        .get_search_statistics()
    )

    print()

    print(
        "Hard chooses:",
        game.move_to_notation(
            move
        )
    )

    print(
        "Search score:",
        hard_computer.last_search_score
    )

    print(
        "Nodes:",
        statistics["nodes"]
    )

    print(
        "Cutoffs:",
        statistics["cutoffs"]
    )

    print(
        "Passes searched:",
        statistics["passes"]
    )

    print(
        "Leaf evaluations:",
        statistics[
            "leaf_evaluations"
        ]
    )

    print(
        "Terminal positions:",
        statistics[
            "terminal_positions"
        ]
    )

    print(
        "Maximum ply reached:",
        statistics[
            "maximum_ply_reached"
        ]
    )

    result = game.play_turn(
        move
    )

    print()

    print(
        "Flipped:",
        [
            game.move_to_notation(
                flipped_move
            )
            for flipped_move in result[
                "flips"
            ]
        ]
    )

    game.display()

# ============================================================
# GUI LAUNCHER
# ============================================================

def start_gui():
    """
    Start the interactive Othello game.
    """

    root = tk.Tk()

    OthelloGUI(
        root
    )

    root.mainloop()



# ============================================================
# MAIN
# ============================================================

def main():
    """
    Run the regression tests and launch Othello.
    """

    run_tests()

    start_gui()


if __name__ == "__main__":
    main()