from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random
import sys


# Game initialization

# Ursina sets up the window, rendering loop, and engine systems
app = Ursina()


# Audio

# Sound that plays whenever a cow is eliminated
hit_sound = Audio('hit', autoplay=False)


# Configuration constants (tunable parameters)

STARTING_COWS = 10        # Number of cows in level 1
COWS_PER_LEVEL = 5          # Additional cows per new level
LEVEL_TIME = 60           # Time limit per level (seconds)
RAY_DISTANCE = 50         # Maximum distance of the shooting ray


# Global game state variables

# These variables represent the current state of the game
cows: list = []           # Active cow entities
level = 1                 # Current level number
score = 0                 # Player score
timer = LEVEL_TIME        # Countdown timer

shots_fired = 0           # Total shots fired
shots_hit = 0             # Successful hits

paused = False            # Pause state flag
game_over = False         # Game over state flag


# Player setup

# FirstPersonController handles camera movement and input
player = FirstPersonController(
    model=None,
    speed=6,
    mouse_sensitivity=Vec2(40, 40)
)
player.gravity = 0        # Disable gravity for flat movement

# Custom crosshair in the center of the screen
player.cursor = Entity(
    parent=camera.ui,
    model='quad',
    color=color.white,
    scale=0.006,
    enabled=True
)


# Ground

# Large flat plane used as the level floor
ground = Entity(
    model='plane',
    scale=50,
    collider='box',
    texture='grass'
)


# UI Text Elements

# These display real-time game information to the player
score_text = Text(text=f"Score: {score}", position=(-0.7, 0.45), background=True, scale=1.2)
level_text = Text(text=f"Level: {level}", position=(-0.1, 0.45), background=True, scale=1.2)
timer_text = Text(text=f"Time: {int(timer)}", position=(0.4, 0.45), background=True, scale=1.2)
accuracy_text = Text(text="Accuracy: 0.0%", position=(-0.1, 0.38), background=True, scale=1.05)


# Pause Menu UI

# Root entity for pause menu elements
menu_root = Entity(parent=camera.ui, enabled=False)

# Semi-transparent background panel
menu_panel = Entity(
    parent=menu_root,
    model='quad',
    scale=(0.6, 0.6),
    color=color.rgba(0, 0, 0, 200)
)

# Pause menu title
title = Text(parent=menu_root, text="PAUSED", y=0.22, scale=2)

# Toggles pause state and enables/disables input
# This demonstrates state-driven control flow
def toggle_pause(value: bool):
    global paused
    paused = value
    menu_root.enabled = value
    mouse.locked = not value
    mouse.visible = value
    player.enabled = not value
    player.cursor.enabled = not value

# Resume game
def on_continue():
    toggle_pause(False)

# Restart game
def on_restart():
    toggle_pause(False)
    reset_game()

# Exit application
def on_quit():
    application.quit()
    sys.exit()

# Pause menu buttons
continue_btn = Button(parent=menu_root, text="Continue", y=0.05, scale=(0.4, 0.08), on_click=on_continue)
restart_btn = Button(parent=menu_root, text="Restart", y=-0.1, scale=(0.4, 0.08), on_click=on_restart)
quit_btn = Button(parent=menu_root, text="Quit", y=-0.25, scale=(0.4, 0.08), on_click=on_quit)


# Game Over Screen

# Separate UI shown when time runs out
gameover_root = Entity(parent=camera.ui, enabled=False)
go_panel = Entity(parent=gameover_root, model='quad', scale=(0.6, 0.5), color=color.rgba(10, 10, 10, 200))
go_text = Text(parent=gameover_root, text="GAME OVER", y=0.18, scale=2)
go_score = Text(parent=gameover_root, text="", y=0.05, scale=1.2)

# Restart from game over screen
def go_restart():
    gameover_root.enabled = False
    reset_game()

# Quit from game over screen
def go_quit():
    application.quit()
    sys.exit()

# Game over buttons
go_restart_btn = Button(parent=gameover_root, text="Restart", y=-0.15, scale=(0.35, 0.08), on_click=go_restart)
go_quit_btn = Button(parent=gameover_root, text="Quit", y=-0.3, scale=(0.35, 0.08), on_click=go_quit)


# Cow Entity (Enemy)

# Each cow is an independent object with its own update logic
class Cow(Entity):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.model = 'cube'
        self.texture = 'white_cube'
        self.color = color.white
        self.scale = (1.5, 1, 2)
        self.collider = 'box'

        # Random starting position and movement direction
        self.position = Vec3(random.uniform(-20, 20), 0.5, random.uniform(-20, 20))
        self.dir = Vec3(random.uniform(-1, 1), 0, random.uniform(-1, 1)).normalized()
        self.alive = True

    # Called automatically every frame by Ursina
    def update(self):
        # State guards prevent logic when unnecessary
        if not self.alive or paused or game_over:
            return

        # Move cow based on direction and delta time
        self.position += self.dir * time.dt * 2

        # Occasionally change direction randomly
        if random.random() < 0.01:
            self.dir = Vec3(random.uniform(-1, 1), 0, random.uniform(-1, 1)).normalized()

        # Bounce back if cow reaches level boundary
        if abs(self.x) > 23 or abs(self.z) > 23:
            self.dir = -self.dir

    # Handles cow elimination animation and cleanup
    def die(self):
        if not self.alive:
            return
        self.alive = False
        self.animate_color(color.red, duration=0.08)
        self.animate_scale(0, duration=0.3, curve=curve.out_expo)
        self.animate_rotation(Vec3(360, 360, 360), duration=0.3)
        destroy(self, delay=0.35)


# Level and spawning logic

def spawn_level():
    global cows, timer

    # Remove existing cows
    for c in list(cows):
        try:
            destroy(c)
        except:
            pass
    cows = []

    # Increase difficulty per level
    cow_count = STARTING_COWS + (level - 1) * COWS_PER_LEVEL
    for _ in range(cow_count):
        cows.append(Cow())

    timer = LEVEL_TIME
    level_text.text = f"Level: {level}"


# Game reset logic

def reset_game():
    global level, score, shots_fired, shots_hit, timer, game_over

    level = 1
    score = 0
    shots_fired = 0
    shots_hit = 0
    timer = LEVEL_TIME
    game_over = False

    update_score_text()
    update_accuracy_text()
    timer_text.text = f"Time: {int(timer)}"
    level_text.text = f"Level: {level}"

    spawn_level()
    player.position = Vec3(0, 1, 0)

    gameover_root.enabled = False
    toggle_pause(False)


# UI helper functions

def update_score_text():
    score_text.text = f"Score: {score}"


def update_accuracy_text():
    acc = (shots_hit / shots_fired * 100) if shots_fired > 0 else 0.0
    accuracy_text.text = f"Accuracy: {acc:.1f}%"


# Input handling (event-driven)

def input(key):
    global shots_fired, shots_hit, score

    # Shooting uses raycasting for hit detection
    if key == 'left mouse down' and not paused and not game_over:
        shots_fired += 1
        hit = raycast(camera.world_position, camera.forward, distance=RAY_DISTANCE)

        # Validate hit target and apply game logic
        if hit.hit and isinstance(hit.entity, Cow) and hit.entity.alive:
            shots_hit += 1
            hit.entity.die()
            hit_sound.play()
            score += 1
            if hit.entity in cows:
                cows.remove(hit.entity)
            update_score_text()
        update_accuracy_text()

    # Toggle pause menu
    if key == 'escape' and not game_over:
        toggle_pause(not paused)

    # Quick restart key
    if key == 'r' and not paused:
        reset_game()


# Main update loop (runs every frame)
    
def update():
    global score, timer, level, game_over

    # Guard clause prevents updates during pause or game over
    if paused or game_over:
        return

    # Advance to next level when all cows are eliminated
    if len(cows) == 0:
        level += 1
        spawn_level()

    # Timer countdown using delta time
    timer -= time.dt
    timer_text.text = f"Time: {int(timer)}"

    # Trigger game over state
    if timer <= 0 and not game_over:
        game_over = True
        go_score.text = (
            f"Final Score: {score}\n"
            f"Accuracy: {(shots_hit / shots_fired * 100 if shots_fired > 0 else 0.0):.1f}%"
        )
        gameover_root.enabled = True
        toggle_pause(True)


# Game start

spawn_level()
mouse.locked = True
mouse.visible = False
player.cursor.enabled = True

app.run()