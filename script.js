document.addEventListener('DOMContentLoaded', () => {
    const generateBtn = document.getElementById('generate-btn');
    const bytesInput = document.getElementById('bytes-input');
    const statusText = document.getElementById('status-text');
    const statusDot = document.getElementById('status-dot');
    const circuitViz = document.getElementById('circuit-viz');
    
    const rawOutput = document.getElementById('raw-output');
    const rawMeta = document.getElementById('raw-meta');
    const hexOutput = document.getElementById('hex-output');
    const qkdBtn = document.getElementById('qkd-btn');
    const bobBox = document.getElementById('bob-box');
    const bobHexOutput = document.getElementById('bob-hex-output');
    const secureTitle = document.getElementById('secure-title');
    const eveToggle = document.getElementById('eve-toggle');

    // Initialize blank circuit array
    const INITIAL_QUBITS = 8;
    renderQubits(INITIAL_QUBITS, 'idle');

    generateBtn.addEventListener('click', async () => {
        const numBytes = parseInt(bytesInput.value) || 32;

        // Stage 1: UI Loading State (Simulating Superposition)
        setUIState('running', 'Initializing Quantum Simulator...');
        generateBtn.disabled = true;
        
        // Render Hadamard Gates (Superposition visually)
        renderQubits(Math.min(numBytes, 12), 'h-gate', 'H');

        // Artificial delay for UI coolness (the quantum effect!)
        await new Promise(r => setTimeout(r, 1200));

        setUIState('running', 'Applying Hadamard Gates... Qubits in Superposition...');
        await new Promise(r => setTimeout(r, 1000));

        setUIState('running', 'Measuring Qubits...');

        // Fetch data from Flask backend
        try {
            const response = await fetch('/api/generate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ num_bytes: numBytes })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || "Unknown error occurred!");
            }

            // Successfully received quantum sequence
            setUIState('done', 'Measurement successful! Keys generated.');
            
            // Render measured states (0s or 1s randomly for visual effect based on raw bit output)
            renderMeasuredQubits(data.raw_bits.substring(0, Math.min(numBytes, 12)));

            // Update UI Outputs
            animateCodeTyping(rawOutput, data.raw_bits, 10);
            rawMeta.innerText = `Generated ${data.bit_length} raw superposition bits using ${data.qubits_used} qubits.`;
            
            animateCodeTyping(hexOutput, data.hex_key, 25);
            
        } catch (error) {
            setUIState('idle', 'Error measuring qubits: ' + error.message);
            statusDot.style.background = '#e74c3c';
            statusDot.style.boxShadow = '0 0 10px rgba(231, 76, 60, 0.5)';
        } finally {
            generateBtn.disabled = false;
        }

    });

    qkdBtn.addEventListener('click', async () => {
        const numBytes = parseInt(bytesInput.value) || 32;

        setUIState('running', 'Entangling Qubit Pairs (EPR states)...');
        generateBtn.disabled = true;
        qkdBtn.disabled = true;
        
        // Show Bob's box
        bobBox.style.display = 'block';
        secureTitle.innerHTML = '<i class="fa-solid fa-shield-halved"></i> Alice\'s Entangled Key';
        
        renderQubits(Math.min(numBytes, 12), 'h-gate', 'cx');
        await new Promise(r => setTimeout(r, 1500));

        setUIState('running', 'Measuring Entangled Qubits...');

        try {
            const isHacking = eveToggle.checked;
            const response = await fetch('/api/generate_qkd', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ num_bytes: numBytes, eavesdrop: isHacking })
            });

            const data = await response.json();
            if (!response.ok) throw new Error(data.error);
            
            const entanglementBroken = data.alice_hex !== data.bob_hex;

            if (entanglementBroken) {
                setUIState('idle', 'DANGER: Eavesdropper Detected! Keys discarded!');
                statusDot.style.background = '#ff0000';
                statusDot.style.boxShadow = '0 0 20px rgba(255, 0, 0, 0.8)';
                bobBox.style.borderColor = '#ff4d4d';
                bobBox.style.background = 'linear-gradient(to right, rgba(255, 0, 0, 0.2), rgba(30, 15, 35, 0.8))';
                document.querySelector('#bob-box h3').innerHTML = '<i class="fa-solid fa-triangle-exclamation"></i> CORRUPTED KEY (EAVESDROP ALERT)';
                document.querySelector('#bob-box h3').style.color = '#ff4d4d';
                document.querySelector('#bob-box .meta-info').innerText = 'The physical quantum link was observed by a 3rd party! No-Cloning Theorem mathematically proves interception. Keys voided.';
            } else {
                setUIState('done', 'Entanglement Verification successful! QKD complete.');
                bobBox.style.borderColor = 'rgba(140, 78, 204, 0.4)';
                bobBox.style.background = 'linear-gradient(to right, rgba(20, 25, 34, 0.9), rgba(30, 15, 35, 0.8))';
                document.querySelector('#bob-box h3').innerHTML = '<i class="fa-solid fa-user-secret"></i> Bob\'s Entangled Key Verification';
                document.querySelector('#bob-box h3').style.color = '#e0b0ff';
                document.querySelector('#bob-box .meta-info').innerText = 'This key matches perfectly due to 100% Spooky Action at a Distance!';
            }
            
            renderMeasuredQubits(data.alice_bits.substring(0, Math.min(numBytes, 12)));

            animateCodeTyping(rawOutput, data.alice_bits, 10);
            rawMeta.innerText = entanglementBroken ? 
                "CORRUPTED: Noise threshold surpassed due to measurement." :
                `Alice and Bob perfectly agreed on ${data.bit_length} bits!`;
            
            animateCodeTyping(hexOutput, data.alice_hex, 25);
            animateCodeTyping(bobHexOutput, data.bob_hex, 25);
            
        } catch (error) {
            setUIState('idle', 'Error in QKD: ' + error.message);
            statusDot.style.background = '#e74c3c';
        } finally {
            generateBtn.disabled = false;
            qkdBtn.disabled = false;
        }
    });

    function setUIState(state, message) {
        statusText.innerText = message;
        statusDot.className = `dot ${state}`;
        if (state === 'running') {
            generateBtn.querySelector('.btn-text').innerText = 'Processing...';
            generateBtn.querySelector('i').className = 'fa-solid fa-circle-notch fa-spin';
        } else if (state === 'done') {
            generateBtn.querySelector('.btn-text').innerText = 'Generate Secure Key';
            generateBtn.querySelector('i').className = 'fa-solid fa-microchip';
        } else {
            generateBtn.querySelector('.btn-text').innerText = 'Generate Secure Key';
            generateBtn.querySelector('i').className = 'fa-solid fa-microchip';
        }
    }

    function renderQubits(count, className, text = '|0⟩') {
        circuitViz.innerHTML = '';
        for (let i = 0; i < count; i++) {
            const q = document.createElement('div');
            q.className = `qubit fade-in ${className}`;
            q.innerText = text;
            q.style.animationDelay = `${i * 0.1}s`;
            circuitViz.appendChild(q);
        }
    }

    function renderMeasuredQubits(bitString) {
        circuitViz.innerHTML = '';
        for (let i = 0; i < bitString.length; i++) {
            const q = document.createElement('div');
            q.className = `qubit fade-in measured`;
            q.innerText = bitString[i];
            q.style.animationDelay = `${i * 0.05}s`;
            circuitViz.appendChild(q);
        }
    }

    // Typewriter effect for code blocks
    function animateCodeTyping(element, text, speed) {
        element.innerText = '';
        let i = 0;
        function typeWriter() {
            if (i < text.length) {
                element.innerHTML += text.charAt(i);
                i++;
                setTimeout(typeWriter, speed);
            }
        }
        typeWriter();
    }
});
