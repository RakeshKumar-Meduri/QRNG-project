import os
import hashlib
from flask import Flask, render_template, jsonify, request
try:
    from qiskit import QuantumCircuit, transpile
    from qiskit_aer import AerSimulator
    QISKIT_AVAILABLE = True
except ImportError:
    QISKIT_AVAILABLE = False

app = Flask(__name__)

def generate_quantum_random_bits(num_bits=256):
    simulator = AerSimulator()
    n_qubits = min(num_bits, 16)
    circuit = QuantumCircuit(n_qubits, n_qubits)
    circuit.h(range(n_qubits))
    circuit.measure(range(n_qubits), range(n_qubits))
    compiled_circuit = transpile(circuit, simulator)
    shots = (num_bits + n_qubits - 1) // n_qubits
    
    result = simulator.run(compiled_circuit, shots=shots, memory=True).result()
    memory = result.get_memory()
    bit_string = ''.join(memory)[:num_bits]
    return bit_string

def generate_entangled_keys(num_bits=256, eavesdrop=False):
    simulator = AerSimulator()
    # Ensure total qubits (n_pairs * 2) is under 29 to avoid AerSimulator memory/coupling limits
    n_pairs = min(num_bits, 12)
    circuit = QuantumCircuit(n_pairs * 2, n_pairs * 2)
    
    # Create Bell states (Entanglement): H on q_even, CNOT from q_even to q_odd
    for i in range(n_pairs):
        circuit.h(i * 2)
        circuit.cx(i * 2, i * 2 + 1)
        
        if eavesdrop:
            # INTERCEPTION: Eve measures the qubit in transit, which collapses the 
            # superposition early or alters it (simulated by an unauthorized rotation)
            # This fundamentally destroys the fragile quantum entanglement correlation!
            circuit.rx(1.57, i * 2 + 1)
        
    circuit.measure(range(n_pairs * 2), range(n_pairs * 2))
    compiled_circuit = transpile(circuit, simulator)
    
    shots = (num_bits + n_pairs - 1) // n_pairs
    result = simulator.run(compiled_circuit, shots=shots, memory=True).result()
    memory = result.get_memory()
    
    alice_bits = ""
    bob_bits = ""
    for shot in memory:
        # Qiskit output is MSB -> LSB. Reverse to map to our 0,1,2,3 order
        shot = shot[::-1]
        for i in range(n_pairs):
            alice_bits += shot[i * 2]
            bob_bits += shot[i * 2 + 1]
            
    return alice_bits[:num_bits], bob_bits[:num_bits]

def qrng_secure_hash(num_bytes=32):
    raw_bits = generate_quantum_random_bits(num_bytes * 8 * 2)
    raw_bytes = int(raw_bits, 2).to_bytes(len(raw_bits) // 8, byteorder='big')
    hashed_entropy = hashlib.sha256(raw_bytes).digest()
    return raw_bits, hashed_entropy[:num_bytes]

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/generate', methods=['POST'])
def generate():
    if not QISKIT_AVAILABLE:
        return jsonify({"error": "Qiskit is not installed on this server."}), 500

    data = request.json or {}
    num_bytes = data.get('num_bytes', 32)
    
    try:
        raw_bits, secure_key = qrng_secure_hash(num_bytes)
        return jsonify({
            "status": "success",
            "raw_bits": raw_bits,
            "hex_key": secure_key.hex(),
            "int_key": str(int.from_bytes(secure_key, 'big')),
            "qubits_used": min(num_bytes * 8 * 2, 16),
            "bit_length": len(raw_bits)
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/generate_qkd', methods=['POST'])
def generate_qkd():
    if not QISKIT_AVAILABLE:
        return jsonify({"error": "Qiskit is not installed on this server."}), 500

    data = request.json or {}
    num_bytes = data.get('num_bytes', 32)
    num_bits = num_bytes * 8
    eavesdrop = data.get('eavesdrop', False)
    
    try:
        alice_bits, bob_bits = generate_entangled_keys(num_bits, eavesdrop)
        
        # Hash them to get identical secure keys
        alice_bytes = int(alice_bits, 2).to_bytes(max(1, len(alice_bits) // 8), byteorder='big')
        bob_bytes = int(bob_bits, 2).to_bytes(max(1, len(bob_bits) // 8), byteorder='big')
        
        alice_key = hashlib.sha256(alice_bytes).digest()[:num_bytes]
        bob_key = hashlib.sha256(bob_bytes).digest()[:num_bytes]

        return jsonify({
            "status": "success",
            "alice_bits": alice_bits,
            "bob_bits": bob_bits,
            "alice_hex": alice_key.hex(),
            "bob_hex": bob_key.hex(),
            "qubits_used": min(num_bits, 16) * 2,
            "bit_length": len(alice_bits)
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    # Run the web application
    app.run(debug=True, host='0.0.0.0', port=5000)
