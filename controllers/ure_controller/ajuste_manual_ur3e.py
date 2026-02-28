#!/usr/bin/env python3
from controller import Robot, Keyboard

TIME_STEP = 32

# Nombres de los joints que vamos a controlar (en el mismo orden que usas normalmente)
joint_names = ["shoulder_lift_joint", "elbow_joint", "wrist_1_joint", "wrist_2_joint"]
joint_steps = [0.05, 0.05, 0.05, 0.05]  # Paso de cada tecla (ajusta si quieres movimientos más finos)
joint_keys_up = [ord('Q'), ord('W'), ord('E'), ord('R')]
joint_keys_down = [ord('A'), ord('S'), ord('D'), ord('F')]

robot = Robot()
keyboard = Keyboard()
keyboard.enable(TIME_STEP)

# Motores y sensores
ur_motors = [robot.getDevice(name) for name in joint_names]
position_sensors = [robot.getDevice(name + "_sensor") for name in joint_names]
for m in ur_motors:
    m.setVelocity(1.0)
for s in position_sensors:
    s.enable(TIME_STEP)

# Inicializamos las posiciones con el valor actual de cada joint
joint_positions = [sensor.getValue() for sensor in position_sensors]
for m, pos in zip(ur_motors, joint_positions):
    m.setPosition(pos)

print("\nControles:")
print(" Q/A = + / - shoulder_lift_joint")
print(" W/S = + / - elbow_joint")
print(" E/D = + / - wrist_1_joint")
print(" R/F = + / - wrist_2_joint")
print(" Presiona 'ESC' para salir.\n")

while robot.step(TIME_STEP) != -1:
    key = keyboard.getKey()
    if key == Keyboard.ESCAPE:
        print("Saliendo del modo manual.")
        break

    # Mueve joints con teclas
    for i in range(4):
        if key == joint_keys_up[i]:
            joint_positions[i] += joint_steps[i]
        elif key == joint_keys_down[i]:
            joint_positions[i] -= joint_steps[i]

    # Aplica la posición actual a los motores
    for m, pos in zip(ur_motors, joint_positions):
        m.setPosition(pos)

    # Imprime la posición actual cada vez que hay cambio
    if key != -1:
        joint_str = ", ".join([f"{name}: {val:.4f}" for name, val in zip(joint_names, joint_positions)])
        print(f"Posiciones actuales de los joints: [{', '.join([f'{val:.4f}' for val in joint_positions])}]")
        print(joint_str)

# Al salir, imprime las posiciones finales
print("\nPosición final de los joints:")
for name, val in zip(joint_names, joint_positions):
    print(f"{name}: {val:.4f}")
print("Copia estos valores para tus posiciones personalizadas.\n")
