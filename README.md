# BSP 3-Party OTP Protocol with Perfect Secrecy

## Overview
In asynchronous networks where messages can be delayed by up to `d` steps, a naive static division of one-time pads among three parties wastes up to 66.7% of the pads if only one party is active. This project implements a 3-party One-Time Pad (OTP) protocol that achieves near-optimal pad efficiency while guaranteeing perfect secrecy. 

Instead of fixed segments, the protocol assigns dynamic roles (Left, Middle, Right). Parties converge bidirectionally, and when a safety threshold is breached, an adaptive role swap is triggered. To eliminate the vulnerability of "lost jump messages" during these swaps, the protocol enforces a strict, deterministic state transition model mapped over a static Binary Space Partitioning (BSP) tree.

## Core Architecture

### Formal State Transition Model
The protocol operates as a rigorous state machine defined by a 6-tuple representing the exact boundaries and future jump targets of the network:

**S = (P_L, J_L, P_ML, P_MR, J_R, P_R)**

* **P_L**: Position of the Left Party.
* **J_L**: Left Jump Spot (computed deterministically via the BSP tree).
* **P_ML**: Left-facing boundary of the Middle Party.
* **P_MR**: Right-facing boundary of the Middle Party.
* **J_R**: Right Jump Spot (computed deterministically via the BSP tree).
* **P_R**: Position of the Right Party.

### Deterministic BSP Segment Tree

To prevent fatal pad collisions caused by lost coordination messages, relocation targets are never negotiated on the fly. Instead, the pad space is pre-partitioned into a static BSP tree. 

When a segment is exhausted (the gap between parties falls below the `2d + 1` safety threshold), the squeezed party jumps to the next available, safe descendant node within the opposite segment. Because the tree is mathematically fixed, all parties can independently deduce the exact landing pad of a relocating party, preserving perfect secrecy even under maximum network delay.

## Repository Structure

* `protocol.py`: The core algorithmic implementation. Contains the `ThreePartyProtocol` class, the BSP tree generator, and the formal state transition logic.
* `server.py`: A local HTTP server that interfaces the Python protocol logic with the frontend visualization tool, serving state data step-by-step.
* `suite.py`: A stratified Monte Carlo simulation suite to test protocol efficiency across various configurations (n up to 1000, d up to 100) and active party subsets.
* `testing.py`: A command-line interactive testing program for terminal-based debugging and step-by-step trace output.
* `index.html`: A web-based visualizer. It features a dynamic pad grid, a historical path-tracing BSP tree, and real-time state tuple monitoring.

## Installation and Usage

### Prerequisites
* Python 3.x
* A modern web browser

### Running the Web Visualization
The web UI provides a step-by-step animation of the state transitions, role swaps, and the dynamic pathing of the BSP tree.

1. Clone the repository and navigate to the project directory.
2. Start the local server:
   ```bash
   python3 server.py
3. Open your web browser and navigate to http://localhost:8000.

Configure your network parameters (N pads, d delay limit) and input the desired batch of messages for parties A, B, and C.

Click "Run Batch" to observe the formal state updates.