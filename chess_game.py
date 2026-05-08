import pygame
import chess
import sys
import os
from typing import Optional, Tuple, Dict

# Initialize Pygame
pygame.init()

# Constants
BOARD_SIZE = 600
SQUARE_SIZE = BOARD_SIZE // 8
FPS = 60

# Colors
LIGHT_SQUARE = (240, 217, 181)
DARK_SQUARE = (181, 136, 99)
HIGHLIGHT_COLOR = (255, 255, 0, 128)
MOVE_HIGHLIGHT = (0, 255, 0, 64)

class ChessGame:
    def __init__(self):
        self.screen = pygame.display.set_mode((BOARD_SIZE, BOARD_SIZE))
        pygame.display.set_caption("Chess Game - Human (White) vs AI (Black)")
        self.clock = pygame.time.Clock()

        self.board = chess.Board()

        # Game state
        self.selected_square = None
        self.valid_moves = []
        self.dragging = False
        self.drag_start = None
        self.drag_pos = None
        self.drag_piece = None

        self.human_turn = True
        self.game_over = False

        # AI depth
        self.ai_depth = 3

        self.piece_images = self.load_piece_images()

    def load_piece_images(self) -> Dict[str, pygame.Surface]:
        pieces = {}
        piece_names = [
            'wP', 'wN', 'wB', 'wR', 'wQ', 'wK',
            'bP', 'bN', 'bB', 'bR', 'bQ', 'bK'
        ]

        for name in piece_names:
            path = f'pieces/{name}.png'

            if os.path.exists(path):
                image = pygame.image.load(path)
                image = pygame.transform.scale(
                    image,
                    (SQUARE_SIZE - 10, SQUARE_SIZE - 10)
                )
                pieces[name] = image
            else:
                pieces[name] = self.create_fallback_piece(name)

        return pieces

    def create_fallback_piece(self, piece_type: str) -> pygame.Surface:
        surface = pygame.Surface(
            (SQUARE_SIZE - 20, SQUARE_SIZE - 20),
            pygame.SRCALPHA
        )

        color = (255, 255, 255) if piece_type[0] == 'w' else (0, 0, 0)

        pygame.draw.rect(surface, color, surface.get_rect(), 2)

        font = pygame.font.Font(None, 40)
        text = font.render(piece_type[1], True, color)
        text_rect = text.get_rect(center=surface.get_rect().center)

        surface.blit(text, text_rect)

        return surface

    def get_piece_image(self, piece: chess.Piece):
        if piece is None:
            return None

        piece_key = ('w' if piece.color == chess.WHITE else 'b') + piece.symbol().upper()
        return self.piece_images.get(piece_key)

    def draw_board(self):
        for row in range(8):
            for col in range(8):
                color = LIGHT_SQUARE if (row + col) % 2 == 0 else DARK_SQUARE

                pygame.draw.rect(
                    self.screen,
                    color,
                    (col * SQUARE_SIZE, row * SQUARE_SIZE,
                     SQUARE_SIZE, SQUARE_SIZE)
                )

    def draw_pieces(self):
        for square in chess.SQUARES:
            piece = self.board.piece_at(square)

            if piece:
                if self.dragging and square == self.drag_start:
                    continue

                image = self.get_piece_image(piece)

                if image:
                    row = 7 - (square // 8)
                    col = square % 8

                    x = col * SQUARE_SIZE + (SQUARE_SIZE - image.get_width()) // 2
                    y = row * SQUARE_SIZE + (SQUARE_SIZE - image.get_height()) // 2

                    self.screen.blit(image, (x, y))

    def draw_dragged_piece(self):
        if self.dragging and self.drag_piece and self.drag_pos:
            image = self.get_piece_image(self.drag_piece)

            if image:
                x = self.drag_pos[0] - image.get_width() // 2
                y = self.drag_pos[1] - image.get_height() // 2

                self.screen.blit(image, (x, y))

    def draw_valid_moves(self):
        if self.selected_square is not None:
            row = 7 - (self.selected_square // 8)
            col = self.selected_square % 8

            s = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
            s.fill(HIGHLIGHT_COLOR)

            self.screen.blit(s, (col * SQUARE_SIZE, row * SQUARE_SIZE))

            for move in self.valid_moves:
                to_row = 7 - (move.to_square // 8)
                to_col = move.to_square % 8

                s = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
                s.fill(MOVE_HIGHLIGHT)

                self.screen.blit(s, (to_col * SQUARE_SIZE, to_row * SQUARE_SIZE))

    def get_square_from_pos(self, pos: Tuple[int, int]):
        x, y = pos

        if 0 <= x < BOARD_SIZE and 0 <= y < BOARD_SIZE:
            col = x // SQUARE_SIZE
            row = y // SQUARE_SIZE
            return (7 - row) * 8 + col

        return None

    def handle_mouse_down(self, pos):
        if self.game_over or not self.human_turn:
            return

        square = self.get_square_from_pos(pos)

        if square is not None:
            piece = self.board.piece_at(square)

            if piece and piece.color == chess.WHITE:
                self.selected_square = square
                self.valid_moves = [
                    move for move in self.board.legal_moves
                    if move.from_square == square
                ]

                self.dragging = True
                self.drag_start = square
                self.drag_piece = piece
                self.drag_pos = pos

    def handle_mouse_move(self, pos):
        if self.dragging:
            self.drag_pos = pos

    def handle_mouse_up(self, pos):
        if self.game_over or not self.human_turn:
            self.dragging = False
            return

        if self.dragging and self.drag_start is not None:
            drop_square = self.get_square_from_pos(pos)
            move_made = False

            if drop_square is not None:
                for move in self.valid_moves:
                    if move.to_square == drop_square:
                        self.make_human_move(move)
                        move_made = True
                        break

            self.dragging = False
            self.selected_square = None
            self.valid_moves = []
            self.drag_start = None
            self.drag_piece = None

            if move_made and not self.game_over:
                self.make_ai_move()

    def make_human_move(self, move):
        if move in self.board.legal_moves:
            self.board.push(move)
            self.human_turn = False
            self.check_game_over()

    def make_ai_move(self):
        if not self.game_over and not self.human_turn:
            best_move = self.get_best_move()

            if best_move:
                self.board.push(best_move)
                self.human_turn = True
                self.check_game_over()

    def evaluate_board(self, board):
        if board.is_checkmate():
            return -10000 if board.turn == chess.WHITE else 10000

        if board.is_stalemate():
            return 0

        values = {
            chess.PAWN: 100,
            chess.KNIGHT: 320,
            chess.BISHOP: 330,
            chess.ROOK: 500,
            chess.QUEEN: 900
        }

        score = 0

        for square in chess.SQUARES:
            piece = board.piece_at(square)

            if piece:
                value = values.get(piece.piece_type, 0)

                if piece.color == chess.WHITE:
                    score += value
                else:
                    score -= value

        return score

    def minimax(self, board, depth, alpha, beta, maximizing):
        if depth == 0 or board.is_game_over():
            return self.evaluate_board(board)

        if maximizing:
            max_eval = float('-inf')

            for move in board.legal_moves:
                board.push(move)
                eval_score = self.minimax(board, depth - 1, alpha, beta, False)
                board.pop()

                max_eval = max(max_eval, eval_score)
                alpha = max(alpha, eval_score)

                if beta <= alpha:
                    break

            return max_eval

        else:
            min_eval = float('inf')

            for move in board.legal_moves:
                board.push(move)
                eval_score = self.minimax(board, depth - 1, alpha, beta, True)
                board.pop()

                min_eval = min(min_eval, eval_score)
                beta = min(beta, eval_score)

                if beta <= alpha:
                    break

            return min_eval

    def get_best_move(self):
        best_move = None
        best_value = float('inf')

        for move in self.board.legal_moves:
            self.board.push(move)

            move_value = self.minimax(
                self.board,
                self.ai_depth - 1,
                float('-inf'),
                float('inf'),
                True
            )

            self.board.pop()

            if move_value < best_value:
                best_value = move_value
                best_move = move

        return best_move

    def check_game_over(self):
        if self.board.is_game_over():
            self.game_over = True
            print("Game Over:", self.board.result())

    def run(self):
        running = True

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

                elif event.type == pygame.MOUSEBUTTONDOWN:
                    self.handle_mouse_down(event.pos)

                elif event.type == pygame.MOUSEBUTTONUP:
                    self.handle_mouse_up(event.pos)

                elif event.type == pygame.MOUSEMOTION:
                    self.handle_mouse_move(event.pos)

            self.draw_board()
            self.draw_valid_moves()
            self.draw_pieces()
            self.draw_dragged_piece()

            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()
        sys.exit()


def main():
    game = ChessGame()
    game.run()


if __name__ == "__main__":
    main()