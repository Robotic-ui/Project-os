import turtle
import time
import random

# ---------------- Configuration ----------------
COLS = 10
ROWS = 20
SQUARE = 25           # pixel size of one grid cell
BORDER = 2            # border width in cells

COLORS = {
    'I': 'cyan',
    'O': 'yellow',
    'T': 'purple',
    'S': 'green',
    'Z': 'red',
    'J': 'blue',
    'L': 'orange',
}

# Shapes defined as lists of (x, y) offsets within a 4x4 bounding box.
SHAPES = {
    'I': [(0, 0), (1, 0), (2, 0), (3, 0)],
    'O': [(0, 0), (1, 0), (0, 1), (1, 1)],
    'T': [(0, 1), (1, 1), (2, 1), (1, 0)],
    'S': [(0, 1), (1, 1), (1, 0), (2, 0)],
    'Z': [(0, 0), (1, 0), (1, 1), (2, 1)],
    'J': [(0, 0), (1, 0), (2, 0), (0, 1)],
    'L': [(0, 0), (1, 0), (2, 0), (2, 1)],
}

# ---------------- Screen setup ----------------
window = turtle.Screen()
window.title("Tetris")
window.bgcolor("black")
window.setup(width=700, height=700)
window.tracer(0)

# Score / info turtle
pen = turtle.Turtle()
pen.speed(0)
pen.shape("square")
pen.color("white")
pen.penup()
pen.hideturtle()
pen.goto(0, 380)

# ---------------- State ----------------
grid = [[None for _ in range(COLS)] for _ in range(ROWS)]
score = 0
lines_cleared = 0
game_over = False


def grid_to_turtle(x, y):
    """Convert grid coordinates (x: 0..COLS-1, y: 0..ROWS-1, y=0 at bottom)
    to turtle screen coordinates."""
    tx = (x - COLS / 2 + 0.5) * SQUARE
    ty = (y - ROWS / 2 + 0.5) * SQUARE
    return tx, ty


def draw_grid():
    for y in range(ROWS):
        for x in range(COLS):
            if grid[y][x]:
                t = turtle.Turtle()
                t.speed(0)
                t.shape("square")
                t.color(COLORS[grid[y][x]])
                t.penup()
                tx, ty = grid_to_turtle(x, y)
                t.goto(tx, ty)


def clear_grid_turtles():
    # Remove any previously drawn block turtles by recreating a fresh canvas.
    # Turtles are stored in a list for cleanup.
    pass


block_turtles = []


def draw_blocks():
    for t in block_turtles:
        t.hideturtle()
        t.goto(1000, 1000)
    block_turtles.clear()
    for y in range(ROWS):
        for x in range(COLS):
            if grid[y][x]:
                t = turtle.Turtle()
                t.speed(0)
                t.shape("square")
                t.color(COLORS[grid[y][x]])
                t.penup()
                tx, ty = grid_to_turtle(x, y)
                t.goto(tx, ty)
                block_turtles.append(t)


def draw_score():
    pen.clear()
    pen.write("Score: {}  Lines: {}".format(score, lines_cleared),
              align="center", font=("Courier", 16, "normal"))


def new_piece():
    """Create a fresh piece at the top center. Returns dict with type, shape offsets, x, y."""
    piece_type = random.choice(list(SHAPES.keys()))
    shape = SHAPES[piece_type]
    return {'type': piece_type, 'shape': list(shape), 'x': 3, 'y': ROWS - 2}


def piece_valid(shape, px, py):
    """Check that the piece at (px, py) fits inside the grid and doesn't overlap existing blocks."""
    for dx, dy in shape:
        gx = px + dx
        gy = py + dy
        if gx < 0 or gx >= COLS or gy < 0 or gy >= ROWS:
            return False
        if grid[gy][gx]:
            return False
    return True


piece_turtles = []


def draw_piece(piece):
    for t in piece_turtles:
        t.hideturtle()
        t.goto(1000, 1000)
    piece_turtles.clear()
    for dx, dy in piece['shape']:
        gx = piece['x'] + dx
        gy = piece['y'] + dy
        if 0 <= gx < COLS and 0 <= gy < ROWS:
            t = turtle.Turtle()
            t.speed(0)
            t.shape("square")
            t.color(COLORS[piece['type']])
            t.penup()
            tx, ty = grid_to_turtle(gx, gy)
            t.goto(tx, ty)
            piece_turtles.append(t)


def rotate_shape(shape):
    """Rotate a shape 90 degrees clockwise around the bounding box."""
    # Compute bounding box
    min_x = min(dx for dx, _ in shape)
    min_y = min(dy for _, dy in shape)
    max_x = max(dx for dx, _ in shape)
    max_y = max(dy for _, dy in shape)
    w = max_x - min_x + 1
    h = max_y - min_y + 1
    new_shape = []
    for dx, dy in shape:
        # Rotate around origin of bounding box
        new_dx = dy
        new_dy = (w - 1) - (dx - min_x)
        new_shape.append((new_dx, new_dy))
    return new_shape


def rotate_piece(piece):
    new_shape = rotate_shape(piece['shape'])
    # Try rotating; if invalid, try a small nudge
    for dx in (0, -1, 1):
        if piece_valid(new_shape, piece['x'] + dx, piece['y']):
            piece['shape'] = new_shape
            piece['x'] += dx
            return True
    return False


def move_piece(piece, dx, dy):
    if piece_valid(piece['shape'], piece['x'] + dx, piece['y'] + dy):
        piece['x'] += dx
        piece['y'] += dy
        return True
    return False


def lock_piece(piece):
    for dx, dy in piece['shape']:
        gx = piece['x'] + dx
        gy = piece['y'] + dy
        if 0 <= gx < COLS and 0 <= gy < ROWS:
            grid[gy][gx] = piece['type']


def clear_lines():
    global score, lines_cleared
    new_grid = []
    cleared = 0
    for y in range(ROWS):
        if all(grid[y][x] for x in range(COLS)):
            cleared += 1
        else:
            new_grid.append(grid[y])
    # Pad with empty rows at the bottom
    while len(new_grid) < ROWS:
        new_grid.insert(0, [None for _ in range(COLS)])
    grid[:] = new_grid
    lines_cleared += cleared
    score += cleared * 100 + (cleared - 1) * 50 if cleared else 0


def check_game_over():
    global game_over
    for x in range(COLS):
        if grid[ROWS - 1][x]:
            game_over = True
            return True
    return False


def show_game_over():
    pen.clear()
    pen.write("GAME OVER - press any key", align="center",
              font=("Courier", 16, "normal"))


def reset_game():
    global grid, score, lines_cleared, game_over, piece
    grid = [[None for _ in range(COLS)] for _ in range(ROWS)]
    score = 0
    lines_cleared = 0
    game_over = False
    piece = new_piece()
    draw_blocks()
    draw_score()


def quit_game():
    window.bye()


def any_key():
    global game_over
    if game_over:
        reset_game()


# Keyboard bindings
window.listen()
window.onkeypress(lambda: move_piece(piece, -1, 0), "Left")
window.onkeypress(lambda: move_piece(piece, 1, 0), "Right")
window.onkeypress(lambda: move_piece(piece, 0, -1), "Down")
window.onkeypress(lambda: rotate_piece(piece), "Up")
window.onkeypress(quit_game, "Escape")
window.onkeypress(any_key, "Return")
window.onkeypress(any_key, "space")

# ---------------- Game loop ----------------
piece = new_piece()
draw_blocks()
draw_score()

fall_delay = 0.5
last_fall = time.time()

while True:
    window.update()

    if game_over:
        time.sleep(0.1)
        continue

    now = time.time()
    if now - last_fall >= fall_delay:
        last_fall = now
        if not move_piece(piece, 0, -1):
            lock_piece(piece)
            clear_lines()
            draw_blocks()
            draw_score()
            if check_game_over():
                show_game_over()
            else:
                piece = new_piece()
                # If new piece spawns overlapping, game over
                if not piece_valid(piece['shape'], piece['x'], piece['y']):
                    game_over = True
                    show_game_over()

    draw_piece(piece)

    time.sleep(0.05)
