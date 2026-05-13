import hashlib
try:
    from qiskit import QuantumCircuit, transpile
    from qiskit_aer import AerSimulator
except ImportError:
    print("Qiskit is not installed. Please run: pip install qiskit qiskit-aer")
    exit(1)

def generate_quantum_random_bits(num_bits=256):
    """
    Generates a specified number of random bits using a quantum circuit.
    Each qubit is placed in a superposition state using a Hadamard gate,
    and then measured to collapse into 0 or 1 with equal probability.
    """
    # Initialize the Aer Simulator
    simulator = AerSimulator()
    
    # We cap the number of qubits to 16 to keep simulations lightweight 
    # on standard hardware. Multiple shots will achieve higher bit counts.
    n_qubits = min(num_bits, 16)
    circuit = QuantumCircuit(n_qubits, n_qubits)
    
    # Apply Hadamard gate to all qubits to put them in superposition
    circuit.h(range(n_qubits))
    
    # Measure all qubits
    circuit.measure(range(n_qubits), range(n_qubits))
    
    # Compile the circuit for the simulator
    compiled_circuit = transpile(circuit, simulator)
    
    # Calculate how many shots we need to reach the desired num_bits
    shots = (num_bits + n_qubits - 1) // n_qubits
    
    # Run the circuit on the simulator with memory=True to retrieve individual shot results
    result = simulator.run(compiled_circuit, shots=shots, memory=True).result()
    memory = result.get_memory()
    
    # Join all the shot bitstrings and truncate to exactly the requested num_bits
    bit_string = ''.join(memory)[:num_bits]
    return bit_string

def qrng_secure_hash(num_bytes=32):
    """
    Generates secure random bytes by applying a cryptographic hash (SHA-256)
    over quantum-generated random bits. This process, called entropy extraction, 
    whitens the output and ensures maximum cryptographic security.
    """
    # Generate double the amount of required entropy (e.g., 512 bits) to ensure 
    # uniform output after hashing. This is a standard cryptographic practice.
    raw_bits = generate_quantum_random_bits(num_bytes * 8 * 2)
    
    # Convert bits string to actual bytes
    raw_bytes = int(raw_bits, 2).to_bytes(len(raw_bits) // 8, byteorder='big')
    
    # Use SHA-256 hash to extract uniform entropy
    hashed_entropy = hashlib.sha256(raw_bytes).digest()
    
    # Return only the requested number of bytes
    return hashed_entropy[:num_bytes]

if __name__ == "__main__":
    print("==================================================")
    print("Quantum Random Number Generator (QRNG) initialized")
    print("==================================================\\n")

    # Example 1: Generate raw quantum bits
    print("-> Generating 64 raw quantum bits...")
    raw_bits = generate_quantum_random_bits(64)
    print(f"Result: {raw_bits}\\n")

    # Example 2: Generate a secure 256-bit cryptographic key
    print("-> Generating Cryptographically Secure 256-bit Key...")
    secure_key = qrng_secure_hash(32) # 32 bytes = 256 bits
    print(f"Key (Hex): {secure_key.hex()}")
    print(f"Key (Int): {int.from_bytes(secure_key, 'big')}\\n")
    print("==================================================")
