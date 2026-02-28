#!/usr/bin/env python3
from controller import Supervisor, DistanceSensor, Motor, PositionSensor
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
import random
import time
import csv

TIME_STEP = 32
EPSILON = 0.1
ALPHA = 0.001
GAMMA = 0.95

POSICION_HOME = [1.6668, 1.9499, 1.6585, 1.3, 1.75, 0.0]
POSICION_PICK = [1.6668, 1.9499, 1.6585, 1.3, 1.75, 0.0]
POSICION_LIFT = [2.2167, 1.9503, 1.6586, 1.3, 1.75, 0.0]
POSICION_RETROCESO = [2.1167, 1.5003, 1.8086, 1.3, 1.75, 0.0]

CAN_DEF = "can(1)"
CONVEYOR_POS = [1.7698, 1.7250, 0.9608]

MAX_WAIT_STEPS = 500       # Máximo de pasos esperando la lata (~16 segundos)
MAX_INTENTOS = 200         # Máximo de intentos por episodio antes de continuar


class QNetwork(nn.Module):
    def __init__(self, input_dim, output_dim):
        super(QNetwork, self).__init__()
        self.fc = nn.Sequential(
            nn.Linear(input_dim, 64),
            nn.ReLU(),
            nn.Linear(64, output_dim)
        )
    def forward(self, x):
        return self.fc(x)


def safe_step(robot, steps=1):
    """Ejecuta robot.step() verificando el valor de retorno. Devuelve False si la simulación terminó."""
    for _ in range(steps):
        if robot.step(TIME_STEP) == -1:
            return False
    return True


def mover_a_joints(motors, posiciones, robot, pasos=20):
    for m, pos in zip(motors, posiciones):
        m.setPosition(pos)
    if not safe_step(robot, pasos):
        return False
    return True


def esperar(robot, segundos=1.0):
    return safe_step(robot, int(segundos * 1000 / TIME_STEP))


def colocar_lata_en_x(motors, x_target, robot):
    joint_pos = X_JOINT_POSITIONS.get(round(x_target, 2))
    if joint_pos:
        if not mover_a_joints(motors, joint_pos, robot):
            return False
        if not esperar(robot, 1.5):
            return False
    else:
        print(f"❗ No hay posición calibrada para X={x_target:.2f}")
    return True


def teletransportar_lata(can_node, conveyor_pos, robot):
    if can_node is None:
        print("❗ Nodo de lata no encontrado.")
        return
    can_node.getField("translation").setSFVec3f(conveyor_pos)
    can_node.getField("rotation").setSFRotation([0, 0, 1, 0])
    robot.step(TIME_STEP)
    can_node.resetPhysics()


def choose_action(q_net, state):
    if random.random() < EPSILON:
        print("🔍 Acción elegida por exploración")
        return random.randint(0, NUM_ACCIONES - 1)
    with torch.no_grad():
        print("🧠 Acción elegida por política (explotación)")
        return q_net(state).argmax().item()


def main():
    robot = Supervisor()
    q_net = QNetwork(1, 1)  # placeholder, se ajustará después
    optimizer = optim.Adam(q_net.parameters(), lr=ALPHA)
    loss_fn = nn.MSELoss()

    # 👉 Crear motores principales
    ur_joints = [
        "shoulder_pan_joint", "shoulder_lift_joint", "elbow_joint",
        "wrist_1_joint", "wrist_2_joint", "wrist_3_joint"
    ]
    motors = [robot.getDevice(j) for j in ur_joints]
    for m in motors:
        m.setVelocity(1.0)

    # 👉 Obtener límites de cada joint
    joint_limits = {j: (m.getMinPosition(), m.getMaxPosition()) for j, m in zip(ur_joints, motors)}

    # 👉 Construir X_JOINT_POSITIONS respetando límites
    global X_JOINT_POSITIONS, X_POSIBLES, NUM_ACCIONES
    X_JOINT_POSITIONS = {}
    x_val = 0.75
    joint_z = 3.10  # un poco debajo de PI
    while x_val <= 1.30:
        pos = [
            1.7167,   # shoulder_pan_joint
            2.3003,   # shoulder_lift_joint
            round(joint_z, 4),  # elbow_joint
            -0.1000,  # wrist_1_joint
            1.7000,   # wrist_2_joint
            0.0       # wrist_3_joint
        ]
        # Clampear cada joint según sus límites
        for i, (name, m) in enumerate(zip(ur_joints, motors)):
            min_p, max_p = joint_limits[name]
            if pos[i] < min_p:
                print(f"⚠️ Valor de {name} ajustado al mínimo permitido ({min_p:.2f})")
                pos[i] = min_p
            if pos[i] > max_p:
                print(f"⚠️ Valor de {name} ajustado al máximo permitido ({max_p:.2f})")
                pos[i] = max_p

        X_JOINT_POSITIONS[round(x_val, 2)] = pos
        x_val += 0.03
        joint_z -= 0.05

    X_POSIBLES = sorted(X_JOINT_POSITIONS.keys())
    NUM_ACCIONES = len(X_POSIBLES)

    # Actualizar red neuronal con número correcto de acciones
    q_net = QNetwork(1, NUM_ACCIONES)
    optimizer = optim.Adam(q_net.parameters(), lr=ALPHA)

    hand_motors = [robot.getDevice(name) for name in [
        "finger_1_joint_1", "finger_2_joint_1", "finger_middle_joint_1"]]

    ds = robot.getDevice("distance sensor")
    ds.enable(TIME_STEP)

    obstacle_node = robot.getFromDef("OBSTACLE3")
    if obstacle_node is None:
        print("❌ OBSTACLE3 no encontrado.")
        return
    obstacle_field = obstacle_node.getField("translation")

    can_node = robot.getFromDef(CAN_DEF)
    if can_node is None:
        print(f"❌ Nodo '{CAN_DEF}' no encontrado. Verifica el DEF en el mundo.")
        return

    # 👉 Obstáculo fijo durante todos los episodios
    x_real = random.choice(X_POSIBLES)
    obstacle_field.setSFVec3f([x_real, 0.71, 0.345])
    robot.step(TIME_STEP)
    print(f"📦 Obstáculo fijo en X = {x_real:.2f}")

    episode = 0
    resultados = []

    while robot.step(TIME_STEP) != -1:
        if episode >= 30:
            with open("resultados.csv", "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["Episodio", "X_real", "X_target", "Error", "Q_val", "Target", "Recompensa", "Loss", "Tiempo", "Intentos"])
                writer.writerows(resultados)
            print("✅ Resultados guardados en 'resultados.csv'")
            break

        if not mover_a_joints(motors, POSICION_HOME, robot):
            break
        for m in hand_motors:
            m.setPosition(m.getMinPosition())
        if not safe_step(robot, 8):
            break

        print("⌛ Esperando lata...")
        wait_count = 0
        while ds.getValue() > 500:
            if robot.step(TIME_STEP) == -1:
                return
            wait_count += 1
            if wait_count >= MAX_WAIT_STEPS:
                print("⚠️ Timeout esperando lata, reposicionando...")
                teletransportar_lata(can_node, CONVEYOR_POS, robot)
                wait_count = 0
        if not safe_step(robot, 14):
            break

        for m in hand_motors:
            m.setPosition(0.85)
        if not safe_step(robot, 28):
            break

        if not mover_a_joints(motors, POSICION_PICK, robot):
            break
        if not mover_a_joints(motors, POSICION_LIFT, robot):
            break

        correcto = False
        start_time = time.time()
        intentos = 0

        while not correcto:
            intentos += 1

            if intentos > MAX_INTENTOS:
                print(f"⚠️ Se alcanzó el límite de {MAX_INTENTOS} intentos. Pasando al siguiente episodio.")
                # Registrar episodio fallido
                resultados.append([
                    episode, x_real, "N/A", "N/A", "N/A",
                    "N/A", -1.0, "N/A", time.time() - start_time, intentos
                ])
                break

            state = torch.tensor([[0.0]])
            action = choose_action(q_net, state)
            x_target = X_POSIBLES[action]
            if not colocar_lata_en_x(motors, x_target, robot):
                return

            error = abs(x_real - x_target)
            reward = 1.0 if error < 0.01 else -1.0

            next_state = torch.tensor([[0.0]])
            with torch.no_grad():
                next_q = q_net(next_state).max()
            q_val = q_net(state)[0, action]
            target = torch.tensor(reward + GAMMA * next_q.item(), dtype=torch.float32)
            loss = loss_fn(q_val, target)

            optimizer.zero_grad()
            loss.backward()
            optimizer.step()

            print(f"""📊 EPISODIO {episode}
🔸 Acción tomada (X target): {x_target:.2f}
🔸 Posición real del obstáculo (X real): {x_real:.2f}
🔸 Error absoluto: {error:.4f}
🔸 Q-valor estimado: {q_val.item():.4f}
🔸 Q-valor target:  {target.item():.4f}
✅ Recompensa: {reward}
📉 Pérdida (loss): {loss.item():.6f}
🧠 Epsilon (exploración): {EPSILON}
📦 Número de acciones: {NUM_ACCIONES}
-----------------------------""")

            if reward > 0.0:
                correcto = True
                motors[5].setPosition(0.0)
                if not safe_step(robot, 8):
                    return

                for m in hand_motors:
                    m.setPosition(m.getMinPosition())
                if not esperar(robot, 1.5):
                    return

                teletransportar_lata(can_node, CONVEYOR_POS, robot)
                if not mover_a_joints(motors, POSICION_RETROCESO, robot):
                    return
                if not mover_a_joints(motors, POSICION_LIFT, robot):
                    return
                if not mover_a_joints(motors, POSICION_PICK, robot):
                    return

                tiempo_total = time.time() - start_time
                print(f"⏱️ Tiempo en episodio: {tiempo_total:.2f} segundos")
                print(f"🔁 Intentos en este episodio: {intentos}")

                resultados.append([
                    episode, x_real, x_target, error, q_val.item(),
                    target.item(), reward, loss.item(), tiempo_total, intentos
                ])
            else:
                print("❌ Posición incorrecta, reintentando...\n")
                if not esperar(robot, 1.0):
                    return

        episode += 1

if __name__ == "__main__":
    main()
