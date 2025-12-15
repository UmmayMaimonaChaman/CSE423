from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math
import random

# Game state variables
game_over = False
life = 5
score = 0
bullets_missed = 0
cheat_mode = False
cheat_vision = False
camera_tracking = False

# Player variables
player_pos = [0, 0, 0]
gun_angle = 0
gun_length = 100

# Camera variables
camera_pos = [0, 500, 500]
camera_angle = 0
camera_height = 500

# Enemy variables
enemies = []
enemy_count = 5
enemy_scale = 1.0
enemy_scale_direction = 0.01

# Bullet variables
bullets = []
bullet_speed = 10

# Grid variables
GRID_LENGTH = 600
fovY = 120

def init_enemies():
    """Initialize enemies at random positions around the grid"""
    global enemies
    enemies = []
    for i in range(enemy_count):
        # Place enemies around the perimeter of the grid
        if i < 4:
            # Corner positions
            x = random.choice([-GRID_LENGTH + 100, GRID_LENGTH - 100])
            y = random.choice([-GRID_LENGTH + 100, GRID_LENGTH - 100])
        else:
            # Random position within grid bounds
            x = random.uniform(-GRID_LENGTH + 100, GRID_LENGTH - 100)
            y = random.uniform(-GRID_LENGTH + 100, GRID_LENGTH - 100)
        
        enemies.append({
            'pos': [x, y, 0],
            'speed': random.uniform(0.1, 0.3),
            'angle': 0
        })

def reset_game():
    """Reset game to initial state"""
    global game_over, life, score, bullets_missed, player_pos, gun_angle, bullets, enemies
    global cheat_mode, cheat_vision, camera_tracking
    
    game_over = False
    life = 5
    score = 0
    bullets_missed = 0
    player_pos = [0, 0, 0]
    gun_angle = 0
    bullets = []
    cheat_mode = False
    cheat_vision = False
    camera_tracking = False
    init_enemies()

def distance(pos1, pos2):
    """Calculate distance between two 3D points"""
    return math.sqrt((pos1[0] - pos2[0])**2 + (pos1[1] - pos2[1])**2 + (pos1[2] - pos2[2])**2)

def check_collision(bullet_pos, enemy_pos, radius=30):
    """Check collision between bullet and enemy"""
    return distance(bullet_pos, enemy_pos) < radius

def check_player_enemy_collision():
    """Check collision between player and enemies"""
    global life, game_over
    for enemy in enemies:
        if distance(player_pos, enemy['pos']) < 50:
            life -= 1
            if life <= 0:
                game_over = True
            # Move enemy away from player
            enemy['pos'][0] = random.uniform(-GRID_LENGTH + 100, GRID_LENGTH - 100)
            enemy['pos'][1] = random.uniform(-GRID_LENGTH + 100, GRID_LENGTH - 100)

def update_enemies():
    """Update enemy positions to move towards player"""
    global enemies, enemy_scale, enemy_scale_direction
    
    # Update enemy scale for breathing effect
    enemy_scale += enemy_scale_direction
    if enemy_scale > 1.2 or enemy_scale < 0.8:
        enemy_scale_direction = -enemy_scale_direction
    
    for enemy in enemies:
        # Calculate direction to player
        dx = player_pos[0] - enemy['pos'][0]
        dy = player_pos[1] - enemy['pos'][1]
        
        # Normalize direction
        dist = math.sqrt(dx*dx + dy*dy)
        if dist > 0:
            dx /= dist
            dy /= dist
        
        # Move enemy towards player
        enemy['pos'][0] += dx * enemy['speed']
        enemy['pos'][1] += dy * enemy['speed']
        
        # Keep enemies within grid bounds
        enemy['pos'][0] = max(-GRID_LENGTH + 50, min(GRID_LENGTH - 50, enemy['pos'][0]))
        enemy['pos'][1] = max(-GRID_LENGTH + 50, min(GRID_LENGTH - 50, enemy['pos'][1]))

def update_bullets():
    """Update bullet positions and check collisions"""
    global bullets, score, bullets_missed, enemies
    
    for bullet in bullets[:]:
        # Move bullet forward
        bullet['pos'][0] += bullet['direction'][0] * bullet_speed
        bullet['pos'][1] += bullet['direction'][1] * bullet_speed
        bullet['pos'][2] += bullet['direction'][2] * bullet_speed
        
        # Check if bullet is out of bounds
        if (abs(bullet['pos'][0]) > GRID_LENGTH + 100 or 
            abs(bullet['pos'][1]) > GRID_LENGTH + 100 or
            abs(bullet['pos'][2]) > 1000):
            bullets.remove(bullet)
            bullets_missed += 1
            if bullets_missed >= 10:
                game_over = True
            continue
        
        # Check collision with enemies
        for enemy in enemies[:]:
            if check_collision(bullet['pos'], enemy['pos']):
                bullets.remove(bullet)
                score += 10
                # Respawn enemy at random position
                enemy['pos'][0] = random.uniform(-GRID_LENGTH + 100, GRID_LENGTH - 100)
                enemy['pos'][1] = random.uniform(-GRID_LENGTH + 100, GRID_LENGTH - 100)
                break

def fire_bullet():
    """Fire a bullet from the gun"""
    global bullets
    
    # Calculate bullet direction based on gun angle
    bullet_direction = [
        math.sin(math.radians(gun_angle)),
        math.cos(math.radians(gun_angle)),
        0
    ]
    
    # Calculate bullet starting position (at gun tip)
    bullet_pos = [
        player_pos[0] + bullet_direction[0] * gun_length,
        player_pos[1] + bullet_direction[1] * gun_length,
        player_pos[2] + 50  # Gun height
    ]
    
    bullets.append({
        'pos': bullet_pos,
        'direction': bullet_direction
    })

def cheat_mode_logic():
    """Handle cheat mode automatic firing"""
    global gun_angle
    
    if not cheat_mode:
        return
    
    # Rotate gun 360 degrees
    gun_angle += 5
    if gun_angle >= 360:
        gun_angle = 0
    
    # Check if any enemy is in line of sight
    for enemy in enemies:
        # Calculate angle to enemy
        dx = enemy['pos'][0] - player_pos[0]
        dy = enemy['pos'][1] - player_pos[1]
        angle_to_enemy = math.degrees(math.atan2(dx, dy))
        
        # Check if enemy is roughly in front of gun
        angle_diff = abs(gun_angle - angle_to_enemy)
        if angle_diff < 30 or angle_diff > 330:  # Within 30 degrees
            # Check if enemy is within reasonable distance
            if distance(player_pos, enemy['pos']) < 300:
                fire_bullet()
                break

def draw_player():
    """Draw the player character according to assignment specifications"""
    global player_pos, gun_angle
    
    glPushMatrix()
    glTranslatef(player_pos[0], player_pos[1], player_pos[2])
    
    # Draw player body (cuboid/torso) - Light brown/tan
    glColor3f(0.8, 0.6, 0.4)  # Light brown/tan
    glPushMatrix()
    glTranslatef(0, 0, 30)  # Position torso above ground
    glScalef(40, 30, 60)  # Make it a cuboid shape
    glutSolidCube(1)
    glPopMatrix()
    
    # Draw player head (sphere) - Black
    glColor3f(0.1, 0.1, 0.1)  # Black
    glTranslatef(0, 0, 70)  # Position head above torso
    glutSolidSphere(20, 10, 10)
    
    # Draw eyes (two small red spheres)
    glColor3f(1.0, 0.0, 0.0)  # Red
    # Left eye
    glPushMatrix()
    glTranslatef(-8, -15, 5)
    glutSolidSphere(3, 8, 8)
    glPopMatrix()
    # Right eye
    glPushMatrix()
    glTranslatef(8, -15, 5)
    glutSolidSphere(3, 8, 8)
    glPopMatrix()
    
    # Draw legs (cylinders) - Blue
    glColor3f(0.2, 0.6, 1.0)  # Blue
    # Left leg
    glPushMatrix()
    glTranslatef(-15, 0, -15)
    gluCylinder(gluNewQuadric(), 8, 8, 45, 8, 1)
    glPopMatrix()
    # Right leg
    glPushMatrix()
    glTranslatef(15, 0, -15)
    gluCylinder(gluNewQuadric(), 8, 8, 45, 8, 1)
    glPopMatrix()
    
    # Draw gun (cylinder) - Dark gray
    glColor3f(0.3, 0.3, 0.3)  # Dark gray
    glRotatef(gun_angle, 0, 0, 1)  # Rotate gun
    glTranslatef(0, 0, 30)  # Move to gun position
    gluCylinder(gluNewQuadric(), 5, 5, gun_length, 8, 1)
    
    # Draw gun barrel (smaller cylinder)
    glColor3f(0.1, 0.1, 0.1)  # Black
    glTranslatef(0, 0, gun_length)
    gluCylinder(gluNewQuadric(), 3, 3, 20, 8, 1)
    
    glPopMatrix()

def draw_enemies():
    """Draw all enemies"""
    global enemies, enemy_scale
    
    for enemy in enemies:
        glPushMatrix()
        glTranslatef(enemy['pos'][0], enemy['pos'][1], enemy['pos'][2])
        
        # Scale for breathing effect
        glScalef(enemy_scale, enemy_scale, enemy_scale)
        
        # Draw enemy body (sphere)
        glColor3f(1.0, 0.2, 0.2)  # Red
        glutSolidSphere(25, 10, 10)
        
        # Draw enemy head (smaller sphere)
        glColor3f(0.8, 0.1, 0.1)  # Darker red
        glTranslatef(0, 0, 25)
        glutSolidSphere(15, 8, 8)
        
        glPopMatrix()

def draw_bullets():
    """Draw all bullets"""
    for bullet in bullets:
        glPushMatrix()
        glTranslatef(bullet['pos'][0], bullet['pos'][1], bullet['pos'][2])
        
        # Draw bullet as cube
        glColor3f(1.0, 1.0, 0.0)  # Yellow
        glutSolidCube(10)
        
        glPopMatrix()

def draw_grid():
    """Draw the grid floor with boundaries"""
    # Draw grid floor
    glBegin(GL_QUADS)
    
    # White quadrant
    glColor3f(1, 1, 1)
    glVertex3f(-GRID_LENGTH, GRID_LENGTH, 0)
    glVertex3f(0, GRID_LENGTH, 0)
    glVertex3f(0, 0, 0)
    glVertex3f(-GRID_LENGTH, 0, 0)
    
    # White quadrant
    glVertex3f(GRID_LENGTH, -GRID_LENGTH, 0)
    glVertex3f(0, -GRID_LENGTH, 0)
    glVertex3f(0, 0, 0)
    glVertex3f(GRID_LENGTH, 0, 0)
    
    # Purple quadrants
    glColor3f(0.7, 0.5, 0.95)
    glVertex3f(-GRID_LENGTH, -GRID_LENGTH, 0)
    glVertex3f(-GRID_LENGTH, 0, 0)
    glVertex3f(0, 0, 0)
    glVertex3f(0, -GRID_LENGTH, 0)
    
    glVertex3f(GRID_LENGTH, GRID_LENGTH, 0)
    glVertex3f(GRID_LENGTH, 0, 0)
    glVertex3f(0, 0, 0)
    glVertex3f(0, GRID_LENGTH, 0)
    glEnd()
    
    # Draw grid lines
    glColor3f(0.5, 0.5, 0.5)
    glBegin(GL_LINES)
    
    # Vertical lines
    for i in range(-GRID_LENGTH, GRID_LENGTH + 1, 50):
        glVertex3f(i, -GRID_LENGTH, 0)
        glVertex3f(i, GRID_LENGTH, 0)
    
    # Horizontal lines
    for i in range(-GRID_LENGTH, GRID_LENGTH + 1, 50):
        glVertex3f(-GRID_LENGTH, i, 0)
        glVertex3f(GRID_LENGTH, i, 0)
    
    glEnd()
    
    # Draw boundaries
    glColor3f(0.3, 0.3, 0.3)
    glBegin(GL_QUADS)
    
    # North boundary
    glVertex3f(-GRID_LENGTH, GRID_LENGTH, 0)
    glVertex3f(GRID_LENGTH, GRID_LENGTH, 0)
    glVertex3f(GRID_LENGTH, GRID_LENGTH, 100)
    glVertex3f(-GRID_LENGTH, GRID_LENGTH, 100)
    
    # South boundary
    glVertex3f(-GRID_LENGTH, -GRID_LENGTH, 0)
    glVertex3f(GRID_LENGTH, -GRID_LENGTH, 0)
    glVertex3f(GRID_LENGTH, -GRID_LENGTH, 100)
    glVertex3f(-GRID_LENGTH, -GRID_LENGTH, 100)
    
    # East boundary
    glVertex3f(GRID_LENGTH, -GRID_LENGTH, 0)
    glVertex3f(GRID_LENGTH, GRID_LENGTH, 0)
    glVertex3f(GRID_LENGTH, GRID_LENGTH, 100)
    glVertex3f(GRID_LENGTH, -GRID_LENGTH, 100)
    
    # West boundary
    glVertex3f(-GRID_LENGTH, -GRID_LENGTH, 0)
    glVertex3f(-GRID_LENGTH, GRID_LENGTH, 0)
    glVertex3f(-GRID_LENGTH, GRID_LENGTH, 100)
    glVertex3f(-GRID_LENGTH, -GRID_LENGTH, 100)
    
    glEnd()

def draw_text(x, y, text, font=GLUT_BITMAP_HELVETICA_18):
    glColor3f(1,1,1)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    
    # Set up an orthographic projection that matches window coordinates
    gluOrtho2D(0, 1000, 0, 800)  # left, right, bottom, top
    
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    
    # Draw text at (x, y) in screen coordinates
    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(font, ord(ch))
    
    # Restore original projection and modelview matrices
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

def keyboardListener(key, x, y):
    """Handles keyboard inputs for player movement, gun rotation, camera updates, and cheat mode toggles."""
    global player_pos, gun_angle, cheat_mode, cheat_vision, game_over
    
    if game_over:
        if key == b'r':
            reset_game()
        return
    
    # Move forward (W key)
    if key == b'w':
        player_pos[0] += math.sin(math.radians(gun_angle)) * 20
        player_pos[1] += math.cos(math.radians(gun_angle)) * 20
    
    # Move backward (S key)
    if key == b's':
        player_pos[0] -= math.sin(math.radians(gun_angle)) * 20
        player_pos[1] -= math.cos(math.radians(gun_angle)) * 20
    
    # Rotate gun left (A key)
    if key == b'a':
        gun_angle += 10
    
    # Rotate gun right (D key)
    if key == b'd':
        gun_angle -= 10
    
    # Toggle cheat mode (C key)
    if key == b'c':
        cheat_mode = not cheat_mode
    
    # Toggle cheat vision (V key)
    if key == b'v':
        cheat_vision = not cheat_vision
    
    # Reset the game if R key is pressed
    if key == b'r':
        reset_game()

def specialKeyListener(key, x, y):
    """Handles special key inputs (arrow keys) for adjusting the camera angle and height."""
    global camera_angle, camera_height
    
    # Move camera up (UP arrow key)
    if key == GLUT_KEY_UP:
        camera_height += 20
    
    # Move camera down (DOWN arrow key)
    if key == GLUT_KEY_DOWN:
        camera_height -= 20
    
    # moving camera left (LEFT arrow key)
    if key == GLUT_KEY_LEFT:
        camera_angle += 5
    
    # moving camera right (RIGHT arrow key)
    if key == GLUT_KEY_RIGHT:
        camera_angle -= 5

def mouseListener(button, state, x, y):
    """Handles mouse inputs for firing bullets (left click) and toggling camera mode (right click)."""
    global camera_tracking, game_over
    
    if game_over:
        return
    
    # Left mouse button fires a bullet
    if button == GLUT_LEFT_BUTTON and state == GLUT_DOWN:
        fire_bullet()
    
    # Right mouse button toggles camera tracking mode
    if button == GLUT_RIGHT_BUTTON and state == GLUT_DOWN:
        camera_tracking = not camera_tracking

def setupCamera():
    """Configures the camera's projection and view settings."""
    global camera_pos, camera_angle, camera_height, player_pos, gun_angle, camera_tracking, cheat_vision
    
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(fovY, 1.25, 0.1, 1500)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    
    if camera_tracking:
        # First-person mode - camera follows gun
        if cheat_vision and cheat_mode:
            # Cheat vision mode - camera follows gun with enhanced view
            camera_x = player_pos[0] + math.sin(math.radians(gun_angle)) * 50
            camera_y = player_pos[1] + math.cos(math.radians(gun_angle)) * 50
            camera_z = player_pos[2] + 100
            
            look_x = player_pos[0] + math.sin(math.radians(gun_angle)) * 200
            look_y = player_pos[1] + math.cos(math.radians(gun_angle)) * 200
            look_z = player_pos[2] + 50
        else:
            # Normal first-person mode
            camera_x = player_pos[0] + math.sin(math.radians(gun_angle)) * 30
            camera_y = player_pos[1] + math.cos(math.radians(gun_angle)) * 30
            camera_z = player_pos[2] + 80
            
            look_x = player_pos[0] + math.sin(math.radians(gun_angle)) * 100
            look_y = player_pos[1] + math.cos(math.radians(gun_angle)) * 100
            look_z = player_pos[2] + 50
    else:
        # Third-person mode - fixed camera position
        camera_x = 500 * math.cos(math.radians(camera_angle))
        camera_y = 500 * math.sin(math.radians(camera_angle))
        camera_z = camera_height
        
        look_x = 0
        look_y = 0
        look_z = 0
    
    gluLookAt(camera_x, camera_y, camera_z,  # Camera position
              look_x, look_y, look_z,         # Look-at target
              0, 0, 1)                        # Up vector

def idle():
    """Idle function that runs continuously for game updates."""
    global game_over
    
    if not game_over:
        update_enemies()
        update_bullets()
        check_player_enemy_collision()
        cheat_mode_logic()
    
    glutPostRedisplay()

def showScreen():
    """Display function to render the game scene."""
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()
    glViewport(0, 0, 1000, 800)
    
    setupCamera()
    
    # Enable depth testing
    glEnable(GL_DEPTH_TEST)
    
    # Draw game elements
    draw_grid()
    
    if not game_over:
        draw_player()
        draw_enemies()
        draw_bullets()
    else:
        # Draw player lying down when game over
        glPushMatrix()
        glTranslatef(player_pos[0], player_pos[1], player_pos[2])
        glRotatef(90, 1, 0, 0)  # Rotate to lie down
        glColor3f(0.2, 0.6, 1.0)
        glutSolidSphere(30, 10, 10)
        glPopMatrix()
    
    # Draw UI text
    draw_text(10, 770, f"Life: {life}")
    draw_text(10, 740, f"Score: {score}")
    draw_text(10, 710, f"Bullets Missed: {bullets_missed}")
    draw_text(10, 680, f"Cheat Mode: {'ON' if cheat_mode else 'OFF'}")
    draw_text(10, 650, f"Camera Mode: {'First Person' if camera_tracking else 'Third Person'}")
    
    if game_over:
        draw_text(400, 400, "GAME OVER - Press R to Restart", GLUT_BITMAP_HELVETICA_18)
    
    glutSwapBuffers()

def main():
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(1000, 800)
    glutInitWindowPosition(0, 0)
    wind = glutCreateWindow(b"Bullet Frenzy - 3D Game")
    
    # Initialize game
    reset_game()
    
    glutDisplayFunc(showScreen)
    glutKeyboardFunc(keyboardListener)
    glutSpecialFunc(specialKeyListener)
    glutMouseFunc(mouseListener)
    glutIdleFunc(idle)
    
    glutMainLoop()

if __name__ == "__main__":
    main()
