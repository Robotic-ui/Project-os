import turtle
import time

window = turtle.Screen()
window.title("Pong")
window.bgcolor("black")
window.setup(width=800, height=600)
window.tracer(0)

# Score
score_left = 0
score_right = 0

# Paddle left (player on the left side of screen)
paddle_left = turtle.Turtle()
paddle_left.speed(0)
paddle_left.shape("square")
paddle_left.color("white")
paddle_left.shapesize(stretch_wid=5, stretch_len=1)
paddle_left.penup()
paddle_left.goto(-350, 0)

# Paddle right (player on the right side of screen)
paddle_right = turtle.Turtle()
paddle_right.speed(0)
paddle_right.shape("square")
paddle_right.color("white")
paddle_right.shapesize(stretch_wid=5, stretch_len=1)
paddle_right.penup()
paddle_right.goto(350, 0)

# Ball
ball = turtle.Turtle()
ball.speed(0)
ball.shape("square")
ball.color("white")
ball.penup()
ball.goto(0, 0)
ball.dx = 3.0   # ball speed on x axis
ball.dy = 3.0   # ball speed on y axis

# Pen
pen = turtle.Turtle()
pen.speed(0)
pen.shape("square")
pen.color("white")
pen.penup()
pen.hideturtle()
pen.goto(0, 260)
pen.write("Player A: 0  Player B: 0", align="center", font=("Courier", 24, "normal"))


def update_score():
    pen.clear()
    pen.write("Player A: {}  Player B: {}".format(score_left, score_right),
              align="center", font=("Courier", 24, "normal"))


def clamp(value, lo, hi):
    return max(lo, min(hi, value))


# Paddle left and right functions
def paddle_left_up():
    y = clamp(paddle_left.ycor() + 20, -270, 270)
    paddle_left.sety(y)


def paddle_left_down():
    y = clamp(paddle_left.ycor() - 20, -270, 270)
    paddle_left.sety(y)


# Paddle right functions
def paddle_right_up():
    y = clamp(paddle_right.ycor() + 20, -270, 270)
    paddle_right.sety(y)


def paddle_right_down():
    y = clamp(paddle_right.ycor() - 20, -270, 270)
    paddle_right.sety(y)


def quit_game():
    window.bye()


# Keyboard bindings
window.listen()
window.onkeypress(paddle_left_up, "w")
window.onkeypress(paddle_left_down, "s")
window.onkeypress(paddle_right_up, "Up")
window.onkeypress(paddle_right_down, "Down")
window.onkeypress(quit_game, "Escape")

# Main game loop
while True:
    window.update()

    # Move the ball
    ball.setx(ball.xcor() + ball.dx)
    ball.sety(ball.ycor() + ball.dy)

    # Top and bottom
    if ball.ycor() > 290:
        ball.sety(290)
        ball.dy *= -1
    elif ball.ycor() < -290:
        ball.sety(-290)
        ball.dy *= -1

    # Left and right
    if ball.xcor() > 350:
        score_left += 1
        update_score()
        ball.goto(0, 0)
        ball.dx *= -1
    elif ball.xcor() < -350:
        score_right += 1
        update_score()
        ball.goto(0, 0)
        ball.dx *= -1

    # Paddle and ball collisions
    if ball.xcor() < -340 and abs(ball.ycor() - paddle_left.ycor()) < 50:
        ball.dx *= -1
    elif ball.xcor() > 340 and abs(ball.ycor() - paddle_right.ycor()) < 50:
        ball.dx *= -1

    time.sleep(0.01)
