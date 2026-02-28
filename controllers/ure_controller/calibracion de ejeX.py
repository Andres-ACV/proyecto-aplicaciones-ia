#!/usr/bin/env python3
from controller import Supervisor
import time

TIME_STEP = 32


def main():
    X_JOINT_POSITIONS = {}
    x_val = 0.75
    joint_z = 3.15

    robot = Supervisor()

    # Configurar motores
    ur_joints = [
        "shoulder_pan_joint", "shoulder_lift_joint", "elbow_joint",
        "wrist_1_joint", "wrist_2_joint", "wrist_3_joint"
    ]
    motors = [robot.getDevice(j) for j in ur_joints]
    for m in motors:
        m.setVelocity(1.0)

    # Nodo del end-effector para verificar posición real
    eef = robot.getFromDef("EEF")
    if eef is None:
        print("❌ Nodo DEF 'EEF' no encontrado. Solo funciona con el UR10e.")
        return

    # Posicionamiento general antes de calibrar
    print("Moviendo a posición general de PLACE...")
    joint_base = [1.7167, 2.3003, 3.15, -0.1000, 1.7000, -0.2500]
    for motor, pos in zip(motors, joint_base):
        motor.setPosition(pos)
    for _ in range(30):
        robot.step(TIME_STEP)

    # Calibrar
    print("X_JOINT_POSITIONS = {")
    tested = set()
    while x_val <= 1.30:
        joint_angles = [1.7167, 2.3003, round(joint_z, 4), -0.1, 1.7000, -0.2500]
        for motor, pos in zip(motors, joint_angles):
            motor.setPosition(pos)

        for _ in range(25):
            robot.step(TIME_STEP)

        eef_pos = eef.getPosition()
        x_real = round(eef_pos[0], 2)

        if x_real not in tested:
            print(f"    {x_real}: {joint_angles},")
            tested.add(x_real)

        x_val += 0.03
        joint_z -= 0.05

    print("}")


if __name__ == "__main__":
    main()
