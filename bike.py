from OpenGL.GL import *
from OpenGL.GLUT import *
import OpenGL.GLUT as GLUTmod
from OpenGL.GLU import *
import math
import random
import sys
import time

# Game state variables
game_over = False
game_paused = False
laps_completed = 0
score = 0
crash_count = 0

# Player bike variables
player_bike_pos = [0, -200, 0]  # Start at bottom of track
player_bike_lane = 0  # 0 = center, -1 = left, 1 = right
player_speed = 0.45  # Slower base speed for better competition

# Opponent bikes
opponent_bikes = []
opponent_count = 2  # Reduced for performance

# Track variables
track_width = 150
track_length = 400
track_curvature = 0.015
# Endless road rendering window and segment size
view_distance = 600
lane_segment = 40

# Obstacles
obstacles = []
obstacle_count = 3

# Camera variables
camera_angle = 0

# Game variables
fovY = 60

# Level/timer variables
current_level = 1
level_start_time = time.time()
level_durations = {1: 30, 2: 30, 3: 30, 4: 30, 5: 600}  # seconds
fifteen_sec_boost_applied = False
level_banner_until = 0.0
win_message = None

# Rain toggles (screen-space overlay)
rain_enabled = False
rain_drops = []
rain_dx = 0.0
rain_dy = -6.0
last_rain_tick = 0.0
rain_interval = 0.03
RAIN_COUNT = 300

def _midpoint_circle_points(cx, cy, r):
    """Yield circle points using midpoint algorithm (first octant mirrored)."""
    x = r
    y = 0
    decision = 1 - r
    points = []
    while y <= x:
        pts = [
            (cx + x, cy + y), (cx + y, cy + x),
            (cx - y, cy + x), (cx - x, cy + y),
            (cx - x, cy - y), (cx - y, cy - x),
            (cx + y, cy - x), (cx + x, cy - y)
        ]
        points.extend(pts)
        y += 1
        if decision <= 0:
            decision += 2 * y + 1
        else:
            x -= 1
            decision += 2 * (y - x) + 1
    return points

def _draw_circle_lines(cx, cy, r):
    glBegin(GL_POINTS)
    for px, py in _midpoint_circle_points(cx, cy, r):
        glVertex3f(px, py, 0)
    glEnd()
    
def _draw_wheel_3d(tire_color=(0.05, 0.05, 0.05), rim_color=(0.9, 0.9, 0.9)):
    """3D-style wheel using torus (tire) and lines (spokes)."""
    glPushMatrix()
    glColor3f(*tire_color)
    GLUTmod.glutSolidTorus(0.8, 12, 12, 24)
    # Spokes
    glColor3f(*rim_color)
    glBegin(GL_LINES)
    for a in range(0, 360, 20):
        rad = math.radians(a)
        glVertex3f(0, 0, 0)
        glVertex3f(12 * math.cos(rad), 12 * math.sin(rad), 0)
    glEnd()
    glPopMatrix()
    
def draw_bike(x, y, z, color=(0.95, 0.9, 0.2), is_opponent=False):
    """Drawing 3D-looking bike. Player bike black; opponents red with white wheels."""
    glPushMatrix()
    glTranslatef(x, y, z)

    # Choose palette
    if is_opponent:
        frame_color = (0.9, 0.1, 0.1)
        tire_color = (0.2, 0.2, 0.2)
        rim_color = (1.0, 1.0, 1.0)
    else:
        frame_color = (0.0, 0.0, 0.0)
        tire_color = (0.1, 0.1, 0.1)
        rim_color = (0.6, 0.6, 0.6)

    # Wheels
    glPushMatrix(); glTranslatef(-18, 0, 0); _draw_wheel_3d(tire_color, rim_color); glPopMatrix()
    glPushMatrix(); glTranslatef(18, 0, 0); _draw_wheel_3d(tire_color, rim_color); glPopMatrix()

    # Frame
    glColor3f(*frame_color if color is None else (0.0,0.0,0.0) if not is_opponent else (0.9,0.1,0.1))
    glBegin(GL_LINES)
    # Rear hub to seat tube
    glVertex3f(-18, 0, 0); glVertex3f(-2, 6, 0)
    # Seat tube to crank
    glVertex3f(-2, 6, 0); glVertex3f(0, -2, 0)
    # Crank to front hub
    glVertex3f(0, -2, 0); glVertex3f(18, 0, 0)
    # Top tube and handle
    glVertex3f(-2, 6, 0); glVertex3f(10, 10, 0)
    glVertex3f(10, 10, 0); glVertex3f(12, 14, 0)
    # Seat
    glVertex3f(-5, 9, 0); glVertex3f(3, 9, 0)
    glEnd()
    
    glPopMatrix()

def draw_track():
    """Draw the racing track with an endless effect around the player.
    Each lane is colored; background has a dark gradient aesthetic."""
    player_y = player_bike_pos[1]
    start_y = int((player_y - view_distance) // lane_segment * lane_segment)
    end_y = int((player_y + view_distance) // lane_segment * lane_segment)

    # Base road
    glBegin(GL_QUADS)
    glColor3f(0.02, 0.02, 0.02)
    glVertex3f(-track_width, player_y - view_distance, -1)
    glColor3f(0.06, 0.06, 0.06)
    glVertex3f(track_width, player_y - view_distance, -1)
    glColor3f(0.12, 0.12, 0.12)
    glVertex3f(track_width, player_y + view_distance, -1)
    glColor3f(0.06, 0.06, 0.06)
    glVertex3f(-track_width, player_y + view_distance, -1)
    glEnd()

    # Lane strips
    lane_colors = [(0.60, 0.75, 0.80), (0.15, 0.35, 0.42), (0.0, 0.0, 0.0)]
    for lane_idx, x_center in enumerate([-track_width/3, 0, track_width/3]):
        half = track_width/3 - 10
        glColor4f(*lane_colors[lane_idx], 0.35)
        glBegin(GL_QUADS)
        glVertex3f(x_center - half, player_y - view_distance, 0)
        glVertex3f(x_center + half, player_y - view_distance, 0)
        glVertex3f(x_center + half, player_y + view_distance, 0)
        glVertex3f(x_center - half, player_y + view_distance, 0)
        glEnd()


# Track boundaries (white lines on both sides)
    glColor3f(0.8, 0.8, 0.8)
    for i in range(start_y, end_y, lane_segment):
        x_offset = math.sin(i * track_curvature) * 30   # calculate offset each step
        glBegin(GL_LINES)
        glVertex3f(-track_width + x_offset, i, 0)
        glVertex3f(-track_width + x_offset, i + lane_segment, 0)
        glVertex3f(track_width + x_offset, i, 0)
        glVertex3f(track_width + x_offset, i + lane_segment, 0)
        glEnd()

# Lane dividers (yellow dashed lines, between lanes)
    glColor3f(1.0, 1.0, 0.0)
    for i in range(start_y, end_y, lane_segment * 2):  # dashed effect (skip one)
        x_offset = math.sin(i * track_curvature) * 30   # same offset applied
        glBegin(GL_LINES)
    # Left divider
        glVertex3f(-track_width/3 + x_offset, i, 0)
        glVertex3f(-track_width/3 + x_offset, i + lane_segment, 0)
    # Right divider
        glVertex3f(track_width/3 + x_offset, i, 0)
        glVertex3f(track_width/3 + x_offset, i + lane_segment, 0)
        glEnd()

def draw_obstacles():
    """Draw obstacles on the track"""
    for obstacle in obstacles:
        glPushMatrix()
        glTranslatef(obstacle['pos'][0], obstacle['pos'][1], obstacle['pos'][2])
        
        # Draw obstacle as a red cube
        glColor3f(1.0, 0.0, 0.0)
        glBegin(GL_QUADS)
        # Front face
        glVertex3f(-8, -8, 0)
        glVertex3f(8, -8, 0)
        glVertex3f(8, 8, 0)
        glVertex3f(-8, 8, 0)
        # Back face
        glVertex3f(-8, -8, 15)
        glVertex3f(8, -8, 15)
        glVertex3f(8, 8, 15)
        glVertex3f(-8, 8, 15)
        # Left face
        glVertex3f(-8, -8, 0)
        glVertex3f(-8, -8, 15)
        glVertex3f(-8, 8, 15)
        glVertex3f(-8, 8, 0)
        # Right face
        glVertex3f(8, -8, 0)
        glVertex3f(8, -8, 15)
        glVertex3f(8, 8, 15)
        glVertex3f(8, 8, 0)
        # Top face
        glVertex3f(-8, -8, 15)
        glVertex3f(8, -8, 15)
        glVertex3f(8, 8, 15)
        glVertex3f(-8, 8, 15)
        # Bottom face
        glVertex3f(-8, -8, 0)
        glVertex3f(8, -8, 0)
        glVertex3f(8, 8, 0)
        glVertex3f(-8, 8, 0)
        glEnd()
        
        glPopMatrix()

def draw_text(x, y, text, font=None):
    if font is None:
        font = GLUTmod.GLUT_BITMAP_HELVETICA_12
    glColor3f(1, 1, 1)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, 800, 0, 600)
    
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    
    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(font, ord(ch))
    
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

def init_obstacles():
    """Initialize obstacles at random positions ahead of the player."""
    global obstacles
    obstacles = []
    base_y = player_bike_pos[1]
    for i in range(obstacle_count):
        x = random.uniform(-track_width + 40, track_width - 40)
        # Place obstacles further apart
        y = base_y + random.uniform(220, view_distance)
        obstacles.append({
            'pos': [x, y, 0],
            'active': True
        })

def init_opponents():
    """Initialize opponent bikes"""
    global opponent_bikes
    opponent_bikes = []
    for i in range(opponent_count):
        lane = random.choice([-1, 0, 1])
        y_pos = random.uniform(-track_length + 100, track_length - 100)
        opponent_bikes.append({
            'pos': [lane * track_width/3, y_pos, 0],
            'speed': max(0.35, min(0.6, player_speed * random.uniform(0.85, 1.15))),
            'lane': lane
        })

def reset_game():
    """Reset game to initial state"""
    global game_over, game_paused, laps_completed, score, crash_count
    global player_bike_pos, player_bike_lane, player_speed
    global current_level, level_start_time, fifteen_sec_boost_applied, level_banner_until
    
    game_over = False
    game_paused = False
    laps_completed = 0
    score = 0
    crash_count = 0
    player_bike_pos = [0, -200, 0]
    player_bike_lane = 0
    # Base speed scales with level
    base_speed = 0.4 + 0.05 * (current_level - 1)
    player_speed = base_speed
    level_start_time = time.time()
    fifteen_sec_boost_applied = False
    level_banner_until = time.time() + 2.0
    
    init_obstacles()
    init_opponents()
    
    print("=== BIKE RACING GAME RESET ===")
    print(f"Laps Completed: {laps_completed}")
    print(f"Score: {score}")
    print(f"Crashes: {crash_count}")

def distance(pos1, pos2):
    """Calculate distance between two 3D points"""
    return math.sqrt((pos1[0] - pos2[0])**2 + (pos1[1] - pos2[1])**2 + (pos1[2] - pos2[2])**2)

def check_collision(bike_pos, obstacle_pos, radius=15):
    """Check collision between bike and obstacle"""
    return distance(bike_pos, obstacle_pos) < radius

def check_lap_completion():
    """Deprecated for endless road. Kept for compatibility."""
    return

def update_player_bike():
    """Update player bike position"""
    global player_bike_pos, player_bike_lane
    
    # Move forward automatically
    player_bike_pos[1] += player_speed
    
    # Increment score over distance
    global score
    score += 1
    
    # Apply track curvature
    x_offset = math.sin(player_bike_pos[1] * track_curvature) * 30
    player_bike_pos[0] = player_bike_lane * track_width/3 + x_offset
    
    # No lap completion for endless mode
    
    # Check collision with obstacles
    for obstacle in obstacles:
        if obstacle['active'] and check_collision(player_bike_pos, obstacle['pos']):
            handle_crash()

    # Check collision with opponents
    for opponent in opponent_bikes:
        if check_collision(player_bike_pos, opponent['pos'], radius=18):
            handle_crash()

def update_opponent_bikes():
    """Update opponent bike positions and recycle them ahead for endless mode."""
    global opponent_bikes
    player_y = player_bike_pos[1]
    
    for opponent in opponent_bikes:
        # Move forward
        opponent['pos'][1] += opponent['speed']
        
        # Apply track curvature
        x_offset = math.sin(opponent['pos'][1] * track_curvature) * 30
        opponent['pos'][0] = opponent['lane'] * track_width/3 + x_offset
        
        # If far behind the player, recycle ahead
        if opponent['pos'][1] < player_y - 100:
            opponent['pos'][1] = player_y + view_distance + random.uniform(50, 300)
            opponent['lane'] = random.choice([-1, 0, 1])

def update_obstacles():
    """Recycle obstacles for endless mode when they fall behind the player."""
    global obstacles
    player_y = player_bike_pos[1]
    for obstacle in obstacles:
        if obstacle['pos'][1] < player_y - 50:
            obstacle['pos'][0] = random.uniform(-track_width + 40, track_width - 40)
            # Respawn further ahead to reduce frequency
            obstacle['pos'][1] = player_y + view_distance + random.uniform(220, 520)
            obstacle['active'] = True

def handle_crash():
    """Handle bike crash"""
    global crash_count, player_bike_pos, player_bike_lane, game_over, opponent_bikes
    
    crash_count += 1
    print(f"CRASH! Total crashes: {crash_count}")
    
    # Reset bike position
    player_bike_pos = [0, -200, 0]
    player_bike_lane = 0
    
    # Reposition opponents ahead to keep them visible after crash
    base_y = player_bike_pos[1]
    for opponent in opponent_bikes:
        opponent['lane'] = random.choice([-1, 0, 1])
        opponent['pos'][1] = base_y + random.uniform(140, 460)
        x_offset = math.sin(opponent['pos'][1] * track_curvature) * 30
        opponent['pos'][0] = opponent['lane'] * track_width/3 + x_offset
    
    if crash_count >= 5:
        game_over = True
        print("GAME OVER - Too many crashes!")

def keyboardListener(key, x, y):
    """Handle keyboard inputs"""
    global player_bike_lane, game_over, game_paused
    global rain_enabled
    
    if game_over:
        if key == b'r':
            reset_game()
        return
    
    if game_paused:
        # Only allow continue, restart, quit while paused
        if key == b'c' and not game_over:
            _advance_level()
        elif key == b'r':
            reset_game()
        elif key == b'q':
            print("Quitting game...")
            glutLeaveMainLoop()
        return
    
    # Move lanes (changed to J/L to free A/B for rain)
    if key == b'j':
        if player_bike_lane > -1:
            player_bike_lane -= 1
            print("Moved to left lane")
    if key == b'l':
        if player_bike_lane < 1:
            player_bike_lane += 1
            print("Moved to right lane")
    
    # Reset game (R key)
    if key == b'r':
        reset_game()
    
    # Quit game (Q key)
    if key == b'q':
        print("Quitting game...")
        glutLeaveMainLoop()
        return

    # Rain toggles
    if key == b'a':
        rain_enabled = True
        print("Rain started")
    if key == b'b':
        rain_enabled = False
        print("Rain stopped")

    # Continue to next level (if not paused between levels, ignore)
    if key == b'c' and not game_over and not game_paused:
        _advance_level()

def specialKeyListener(key, x, y):
    """Handle special key inputs"""
    global camera_angle
    global player_speed
    
    # Rotate camera left (LEFT arrow key)
    if key == GLUT_KEY_LEFT:
        camera_angle += 3
    
    # Rotate camera right (RIGHT arrow key)
    if key == GLUT_KEY_RIGHT:
        camera_angle -= 3

    # Speed control
    if key == GLUT_KEY_UP:
        player_speed = min(player_speed + 0.05, 1.5)
    if key == GLUT_KEY_DOWN:
        player_speed = max(player_speed - 0.05, 0.1)

def setupCamera():
    """Configure camera settings"""
    global camera_angle, player_bike_pos
    
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(fovY, 1.0, 0.1, 800)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    
    # Follow player bike
    camera_x = player_bike_pos[0] + 80 * math.cos(math.radians(camera_angle))
    camera_y = player_bike_pos[1] - 120
    camera_z = 100
    
    look_x = player_bike_pos[0]
    look_y = player_bike_pos[1] + 60
    look_z = player_bike_pos[2]
    
    gluLookAt(camera_x, camera_y, camera_z,  # Camera position
              look_x, look_y, look_z,         # Look-at target
              0, 0, 1)                        # Up vector

def idle():
    """Idle function for game updates"""
    global game_over, game_paused
    global level_start_time, fifteen_sec_boost_applied, current_level
    global obstacle_count, opponent_count, player_speed
    
    if not game_over and not game_paused:
        update_player_bike()
        update_opponent_bikes()
        update_obstacles()
        # Timed difficulty and level progression
        elapsed = time.time() - level_start_time
        if elapsed > 15 and not fifteen_sec_boost_applied:
            player_speed = min(player_speed + 0.1, 1.2)
            obstacle_count = min(obstacle_count + 1, 7)
            opponent_count = min(opponent_count + 1, 6)
            fifteen_sec_boost_applied = True
            init_obstacles()
            init_opponents()
        # Level completion check
        if elapsed >= level_durations.get(current_level, 30):
            if current_level < 5:
                game_paused = True
                print(f"Level {current_level} complete! Press C to continue.")
            else:
                global win_message
                win_message = "WINNER! You finished the battle run."
                game_paused = True
    
    glutPostRedisplay()

def showScreen():
    """Display function to render the game scene"""
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()
    
    setupCamera()
    
    # Draw game elements
    draw_track()
    draw_obstacles()
    
    # Draw player bike (black)
    draw_bike(player_bike_pos[0], player_bike_pos[1], player_bike_pos[2], None, is_opponent=False)
    
    # Draw opponent bikes
    for opponent in opponent_bikes:
        draw_bike(opponent['pos'][0], opponent['pos'][1], opponent['pos'][2], None, is_opponent=True)
    
    # Draw UI text
    draw_text(10, 570, f"Laps: {laps_completed}")
    draw_text(10, 550, f"Score: {score}")
    draw_text(10, 530, f"Crashes: {crash_count}")
    draw_text(10, 510, f"Speed: {player_speed:.1f}")
    
    # Rain overlay and messages
    _draw_rain_overlay()
    
    # Game control instructions
    draw_text(10, 490, "Controls: J/L - Lanes, Arrows - Camera & Speed, A/B Rain, C Continue")

    # Show level banner briefly after reset/advance
    if time.time() < level_banner_until:
        draw_text(300, 560, f"Level {current_level} | Score: {score}")
    
    if game_paused:
        if win_message is not None:
            draw_text(180, 300, f"{win_message} Press R to restart.")
        elif current_level < 5:
            draw_text(220, 320, f"Congrats! You passed Level {current_level}. Press C to continue.")
            draw_text(260, 300, f"Score: {score}")
    
    if game_over:
        draw_text(300, 250, "GAME OVER - Press R to Restart", GLUTmod.GLUT_BITMAP_HELVETICA_12)
    
    glutSwapBuffers()

def init():
    """Initialize OpenGL settings"""
    glClearColor(0.0, 0.0, 0.0, 1.0)  # Black background
    glPointSize(2.0)
    glEnable(GL_DEPTH_TEST)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    
    # Initialize game
    reset_game()

    # Seed rain positions
    global rain_drops
    rain_drops = []
    for _ in range(RAIN_COUNT):
        rain_drops.append([random.randint(0, 800), random.randint(0, 600)])

def _draw_rain_overlay():
    if not rain_enabled:
        return
    global last_rain_tick, rain_drops
    now = time.time()
    if now - last_rain_tick > rain_interval:
        # Update rain
        for drop in rain_drops:
            drop[0] += rain_dx
            drop[1] += rain_dy
            if drop[1] < 0 or drop[0] < -10 or drop[0] > 810:
                drop[0] = random.randint(-10, 810)
                drop[1] = 600
        last_rain_tick = now

    # Draw in screen space
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, 800, 0, 600)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glBegin(GL_LINES)
    for idx, drop in enumerate(rain_drops):
        if idx % 2 == 0:
            glColor3f(0.5, 0.7, 1.0)
        else:
            glColor3f(0.8, 0.9, 1.0)
        glVertex2f(drop[0], drop[1])
        glVertex2f(drop[0] + 3, drop[1] - 12)
    glEnd()
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

def _advance_level():
    global current_level, game_paused, level_start_time, fifteen_sec_boost_applied
    global obstacle_count, opponent_count, player_speed
    if current_level >= 5:
        return
    current_level += 1
    # Increase difficulty per level
    obstacle_count = min(obstacle_count + 1, 9)
    opponent_count = min(opponent_count + 1, 7)
    player_speed = min(player_speed + 0.05, 1.3)
    fifteen_sec_boost_applied = False
    game_paused = False
    level_start_time = time.time()
    global level_banner_until
    level_banner_until = level_start_time + 2.0
    init_obstacles()
    init_opponents()

def main():
    try:
        glutInit()
        glutInitDisplayMode(GLUT_RGBA | GLUT_DOUBLE | GLUT_DEPTH)
        glutInitWindowSize(800, 600)
        glutInitWindowPosition(100, 100)
        wind = glutCreateWindow(b"3D Bike Racing Game")
        
        glutDisplayFunc(showScreen)
        glutIdleFunc(idle)
        glutSpecialFunc(specialKeyListener)
        glutMouseFunc(lambda *args: None)  # No mouse needed
        glutKeyboardFunc(keyboardListener)
        
        init()
        
        print("=== 3D BIKE RACING GAME STARTED ===")
        print("Controls:")
        print("J/L - Change lanes | A - Rain ON | B - Rain OFF")
        print("Arrow Keys: LEFT/RIGHT camera, UP/DOWN speed")
        print("R - Restart | Q - Quit | C - Continue (between levels)")
        print("Goal: Survive levels, avoid obstacles and opponents, finish Level 5 to win")
        
        glutMainLoop()
    except Exception as e:
        print(f"Error starting game: {e}")
        input("Press Enter to exit...")

if __name__ == "__main__":
    main()