from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import random
import time

rain_count = 300
rain = []
rain_dx = 0.0
rain_dy = -5.0

bg_color = [0.1, 0.1, 0.1]
house_color = [0.5, 0.5, 0.5]
transition_target = None
transition_speed = 0.002

DAY_BG = [0.8, 0.9, 1.0]
NIGHT_BG = [0.1, 0.1, 0.1]
DAY_HOUSE = [1, 1, 0.95]
NIGHT_HOUSE = [0.5, 0.5, 0.5]

last_rain_time = 0
rain_interval = 0.03

for i in range(rain_count):
    x = random.randint(0, 500)
    y = random.randint(0, 500)
    rain.append([x, y])

def iterate():
    glViewport(0, 0, 500, 500)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    glOrtho(0.0, 500, 0.0, 500, 0.0, 1.0)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()

def draw_house():
    # House body er value
    glColor3f(1, 1, 0.95)
    glBegin(GL_TRIANGLES)
    glVertex2f(170, 200)
    glVertex2f(330, 200)
    glVertex2f(330, 350)
    glVertex2f(170, 200)
    glVertex2f(330, 350)
    glVertex2f(170, 350)
    glEnd()
    # Roof er value
    glColor3f(0.4, 0.2, 0.8)
    glBegin(GL_TRIANGLES)
    glVertex2f(150, 350)
    glVertex2f(350, 350)
    glVertex2f(250, 420)
    glEnd()
    # Door er value
    glColor3f(0.2, 0.6, 1)
    glBegin(GL_TRIANGLES)
    glVertex2f(230, 200)
    glVertex2f(270, 200)
    glVertex2f(270, 260)
    glVertex2f(230, 200)
    glVertex2f(270, 260)
    glVertex2f(230, 260)
    glEnd()
    # Door knob er value
    glColor3f(0, 0, 0)
    glPointSize(5)
    glBegin(GL_POINTS)
    glVertex2f(260, 230)
    glEnd()
    # Windows er value
    glColor3f(0.2, 0.6, 1)
    glBegin(GL_TRIANGLES)
    glVertex2f(185, 270)
    glVertex2f(215, 270)
    glVertex2f(215, 300)
    glVertex2f(185, 270)
    glVertex2f(215, 300)
    glVertex2f(185, 300)
    glVertex2f(285, 270)
    glVertex2f(315, 270)
    glVertex2f(315, 300)
    glVertex2f(285, 270)
    glVertex2f(315, 300)
    glVertex2f(285, 300)
    glEnd()
    # Window lines er value
    glColor3f(0,0,0)
    glBegin(GL_LINES)
    glVertex2f(200, 270)
    glVertex2f(200, 300)
    glVertex2f(185, 285)
    glVertex2f(215, 285)
    glVertex2f(300, 270)
    glVertex2f(300, 300)
    glVertex2f(285, 285)
    glVertex2f(315, 285)
    glEnd()

def draw_trees():
    triangle_width = 25
    num_triangles = 500 // triangle_width
    base_y = 300 
    tip_y = 350 
    for i in range(num_triangles):
        x = i * triangle_width
        glBegin(GL_TRIANGLES)
        glColor3f(0.0, 0.5, 0.0)
        glVertex2f(x, base_y)
        glColor3f(0.0, 1.0, 0.0) 
        glVertex2f(x + triangle_width / 2, tip_y)
        glColor3f(0.0, 0.5, 0.0)
        glVertex2f(x + triangle_width, base_y)
        glEnd()

def draw_ground():
    glColor3f(0.5, 0.3, 0.05)
    glBegin(GL_TRIANGLES)
    glVertex2f(0, 0)
    glVertex2f(500, 0)
    glVertex2f(500, 350)
    glVertex2f(0, 0)
    glVertex2f(500, 350)
    glVertex2f(0, 350)
    glEnd()

def draw_rain():
    glBegin(GL_LINES)
    idx = 0
    for drop in rain:
        if idx % 2 == 0:
            glColor3f(0.5, 0.7, 1.0) 
        else:
            glColor3f(0.8, 0.9, 1.0)
        glVertex2f(drop[0] + rain_dx, drop[1])
        glVertex2f(drop[0] + rain_dx*2, drop[1]-15+rain_dx)
        idx += 1
    glEnd()

def update_rain():
    global rain
    for drop in rain:
        drop[1] += rain_dy
        if drop[1] < 0 or drop[0] < -10 or drop[0] > 510:
            drop[0] = random.randint(-10, 510)
            drop[1] = 500


def update_transition():
    global bg_color, transition_target
    if transition_target is not None:
        done = True
        for i in range(3):
            if bg_color[i] < transition_target[0][i] - 0.01:
                done = False
                bg_color[i] += transition_speed
            elif bg_color[i] > transition_target[0][i] + 0.01:
                done = False
                bg_color[i] -= transition_speed
        if done:
            bg_color[:] = transition_target[0][:]
            transition_target = None

def showScreen():
    global last_rain_time
    glClearColor(bg_color[0], bg_color[1], bg_color[2], 1)
    glClear(GL_COLOR_BUFFER_BIT)
    glClear(GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()
    iterate()
    
    now = time.time()
    if now - last_rain_time > rain_interval:
        update_rain()
        last_rain_time = now
    
    update_transition()
    draw_ground()
    draw_trees()
    draw_house()
    draw_rain()
    glutSwapBuffers()
    glutPostRedisplay()

def specialKey(key, x, y):
    global rain_dx
    if key == GLUT_KEY_LEFT:
        rain_dx = max(-5, rain_dx - 2.0)
    elif key == GLUT_KEY_RIGHT:
        rain_dx = min(5, rain_dx + 2.0)
    glutPostRedisplay()

def keyboard(key, x, y):
    global transition_target
    if key == b'd':
        transition_target = (DAY_BG, DAY_HOUSE)
    elif key == b'c':
        transition_target = (NIGHT_BG, NIGHT_HOUSE)
    glutPostRedisplay()

glutInit()
glutInitDisplayMode(GLUT_RGBA)
glutInitWindowSize(500, 500)
glutInitWindowPosition(100, 100)
glutCreateWindow(b"Task 1: House in Rain")
glutDisplayFunc(showScreen)
glutSpecialFunc(specialKey)
glutKeyboardFunc(keyboard)
glutMainLoop() 