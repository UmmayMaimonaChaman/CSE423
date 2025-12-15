from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import random
import time

points = []  #[x, y, dx, dy, r, g, b, visible]
speed = 0.05
blinking = False
frozen = False
bg_color = [0, 0, 0]

window_size = 500
blink_state = True
last_blink_time = 0
blink_interval = 0.5

def iterate():
    glViewport(0, 0, window_size, window_size)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    glOrtho(0.0, window_size, 0.0, window_size, 0.0, 1.0)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()

def draw_box():
    glColor3f(1, 1, 1)
    glBegin(GL_LINE_LOOP)
    glVertex2f(10, 10)
    glVertex2f(window_size-10, 10)
    glVertex2f(window_size-10, window_size-10)
    glVertex2f(10, window_size-10)
    glEnd()

def draw_points():
    glPointSize(7)
    glBegin(GL_POINTS)
    for p in points:
        if p[7]:
            glColor3f(p[4], p[5], p[6])
        else:
            glColor3f(*bg_color)
        glVertex2f(p[0], p[1])
    glEnd()

def update_points(val):
    global points
    if not frozen:
        for p in points:
            p[0] += p[2] * speed
            p[1] += p[3] * speed
            if p[0] <= 12 or p[0] >= window_size-12:
                p[2] *= -1
            if p[1] <= 12 or p[1] >= window_size-12:
                p[3] *= -1
    glutPostRedisplay()

def mouse(button, state, x, y):
    global blinking
    if frozen:
        return
    if button == GLUT_RIGHT_BUTTON and state == GLUT_DOWN:
        # Spawn point at (x, window_size-y)
        dx = random.choice([-1, 1])
        dy = random.choice([-1, 1])
        r, g, b = random.random(), random.random(), random.random()
        points.append([x, window_size-y, dx, dy, r, g, b, True])
    elif button == GLUT_LEFT_BUTTON and state == GLUT_DOWN:
        blinking = not blinking
        if not blinking:
            for p in points:
                p[7] = True
    glutPostRedisplay()

def specialKey(key, x, y):
    global speed
    if frozen:
        return
    if key == GLUT_KEY_UP:
        speed += 0.1
    elif key == GLUT_KEY_DOWN:
        speed = max(0.01, speed-0.1)
    glutPostRedisplay()

def keyboard(key, x, y):
    global frozen
    if key == b' ':
        frozen = not frozen
    glutPostRedisplay()

def showScreen():
    global blink_state, last_blink_time
    global points
    if not frozen:
        for p in points:
            p[0] += p[2] * speed
            p[1] += p[3] * speed
            if p[0] <= 12 or p[0] >= window_size-12:
                p[2] *= -1
            if p[1] <= 12 or p[1] >= window_size-12:
                p[3] *= -1
    glClearColor(*bg_color, 1)
    glClear(GL_COLOR_BUFFER_BIT)
    glClear(GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()
    iterate()
    draw_box()

    if blinking and not frozen:
        now = time.time()
        if now - last_blink_time > blink_interval:
            blink_state = not blink_state
            last_blink_time = now
        for p in points:
            p[7] = blink_state
    draw_points()
    glutSwapBuffers()
    glutPostRedisplay()

glutInit()
glutInitDisplayMode(GLUT_RGBA)
glutInitWindowSize(window_size, window_size)
glutInitWindowPosition(200, 100)
glutCreateWindow(b"Task 2: Amazing Box")
glutDisplayFunc(showScreen)
glutMouseFunc(mouse)
glutSpecialFunc(specialKey)
glutKeyboardFunc(keyboard)
glutMainLoop() 