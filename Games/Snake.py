import turtle
import time
import random

FONT = ("Courier", 20, "normal")
START_DELAY = 0.1
MIN_DELAY = 0.03
GRID_STEP = 20
BOUND = 290

delay = START_DELAY

# scores
score = 0
high_score = 0
game_over = False

# setup screen
window = turtle.Screen()
window.title("Snake Game")
window.bgcolor('black')
window.setup(width=600, height=600)
window.tracer(0)

# snake head
head = turtle.Turtle()
head.speed(0)
head.shape("square")
head.color("white")
head.penup()
head.goto(0, 0)
head.direction = "stop"

# food
food = turtle.Turtle()
food.speed(0)
food.shape("square")
food.color("red")
food.penup()
food.goto(0, 100)

segments = []

# scoreboard
sc = turtle.Turtle()
sc.speed(0)
sc.shape("square")
sc.color("white")
sc.penup()
sc.hideturtle()
sc.goto(0, 260)


def update_score():
    sc.clear()
    sc.write("score: {}  High score: {}".format(score, high_score),
             align="center", font=FONT)


def show_game_over():
    sc.clear()
    sc.write("GAME OVER - press any key", align="center", font=FONT)


def go_up():
    if head.direction != "down":
        head.direction = "up"


def go_down():
    if head.direction != "up":
        head.direction = "down"


def go_left():
    if head.direction != "right":
        head.direction = "left"


def go_right():
    if head.direction != "left":
        head.direction = "right"


def move():
    if head.direction == "up":
        head.sety(head.ycor() + GRID_STEP)
    elif head.direction == "down":
        head.sety(head.ycor() - GRID_STEP)
    elif head.direction == "left":
        head.setx(head.xcor() - GRID_STEP)
    elif head.direction == "right":
        head.setx(head.xcor() + GRID_STEP)


def reset_round():
    global score, delay, game_over
    time.sleep(0.8)
    head.goto(0, 0)
    head.direction = "stop"
    for segment in segments:
        segment.goto(1000, 1000)
    segments.clear()
    score = 0
    delay = START_DELAY
    game_over = False
    update_score()


def quit_game():
    window.bye()


def any_key():
    global game_over
    if game_over:
        reset_round()


# keyboard bindings
window.listen()
window.onkeypress(go_up, "w")
window.onkeypress(go_down, "s")
window.onkeypress(go_left, "a")
window.onkeypress(go_right, "d")
window.onkeypress(quit_game, "Escape")
window.onkeypress(any_key, "Return")
window.onkeypress(any_key, "space")

update_score()

# main loop
while True:
    window.update()

    if game_over:
        time.sleep(0.1)
        continue

    # check collision with border
    if head.xcor() > BOUND or head.xcor() < -BOUND or head.ycor() > BOUND or head.ycor() < -BOUND:
        game_over = True
        show_game_over()
        continue

    # check collision with food
    if head.distance(food) < GRID_STEP:
        steps = BOUND // GRID_STEP
        x = random.randint(-steps, steps) * GRID_STEP
        y = random.randint(-steps, steps) * GRID_STEP
        food.goto(x, y)

        new_segment = turtle.Turtle()
        new_segment.speed(0)
        new_segment.shape("square")
        new_segment.color("white")
        new_segment.penup()
        segments.append(new_segment)

        delay = max(MIN_DELAY, delay - 0.001)
        score += 10

        if score > high_score:
            high_score = score
        update_score()

    # move the segments in reverse order
    for index in range(len(segments) - 1, 0, -1):
        segments[index].goto(segments[index - 1].xcor(), segments[index - 1].ycor())
    # move segment 0 to head
    if len(segments) > 0:
        segments[0].goto(head.xcor(), head.ycor())

    move()

    # check for collision with body
    for segment in segments:
        if segment.distance(head) < GRID_STEP:
            game_over = True
            show_game_over()
            break

    time.sleep(delay)
