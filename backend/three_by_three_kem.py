from flask import Flask, request, jsonify
from flask_cors import CORS
import numpy as np
import random
import math
from config import get_config

# Get appropriate configuration
config_class = get_config()

app = Flask(__name__)
app.config.from_object(config_class)
CORS(app)

class ThreeByThreeKEM:
    def __init__(self, q=17):
        self.q = q
    
    def mod_operation(self, value):
        """Modular operation ensuring positive result"""
        return ((value % self.q) + self.q) % self.q
    
    def matrix_vector_mult(self, matrix, vector):
        """Matrix-vector multiplication"""
        result = []
        for row in matrix:
            sum_val = sum(row[i] * vector[i] for i in range(len(vector)))
            result.append(sum_val)
        return result
    
    def vector_add(self, v1, v2):
        """Vector addition"""
        return [v1[i] + v2[i] for i in range(len(v1))]
    
    def dot_product(self, v1, v2):
        """Dot product of two vectors"""
        return sum(v1[i] * v2[i] for i in range(len(v1)))
    
    def text_to_binary(self, text):
        """Convert text to binary string"""
        try:
            # Convert each character to 8-bit binary
            binary_str = ''.join(format(ord(char), '08b') for char in text)
            return binary_str
        except Exception as e:
            raise ValueError(f"Error converting text to binary: {str(e)}")
    
    def binary_to_text(self, binary_str):
        """Convert binary string to text"""
        try:
            # Ensure binary string length is multiple of 8
            while len(binary_str) % 8 != 0:
                binary_str += '0'  # Pad with zeros
            
            # Convert each 8-bit chunk back to character
            text = ''
            for i in range(0, len(binary_str), 8):
                byte = binary_str[i:i+8]
                if len(byte) == 8:
                    char_code = int(byte, 2)
                    if char_code > 0:  # Skip null characters from padding
                        text += chr(char_code)
            
            return text.rstrip('\x00')  # Remove any null padding
        except Exception as e:
            raise ValueError(f"Error converting binary to text: {str(e)}")
    
    def calculate_bits_per_encryption(self):
        """Calculate how many bits we can encrypt per round"""
        # For better reliability, encrypt 1 bit at a time
        return 1
    
    def chunk_binary(self, binary_str, chunk_size):
        """Split binary string into chunks"""
        chunks = []
        for i in range(0, len(binary_str), chunk_size):
            chunk = binary_str[i:i+chunk_size]
            # Pad chunk to full size if needed
            while len(chunk) < chunk_size:
                chunk += '0'
            chunks.append(chunk)
        return chunks
    
    def binary_to_int(self, binary_str):
        """Convert binary string to integer"""
        if not binary_str:
            return 0
        return int(binary_str, 2)
    
    def int_to_binary(self, num, bits):
        """Convert integer to binary string with fixed width"""
        return format(num, f'0{bits}b')

    def generate_keypair(self, matrix_A, secret_s, error_e):
        """
        Step 1: t = A⋅s + e mod q
        Generate public/private keypair
        """
        # Calculate A⋅s
        As = self.matrix_vector_mult(matrix_A, secret_s)
        
        # Add error: A⋅s + e
        As_plus_e = self.vector_add(As, error_e)
        
        # Apply modular operation: t = (A⋅s + e) mod q
        public_t = [self.mod_operation(val) for val in As_plus_e]
        
        return {
            'public_key': {
                'A': matrix_A,
                't': public_t
            },
            'private_key': {
                's': secret_s
            },
            'steps': [
                f"Matrix A = {matrix_A}",
                f"Secret vector s = {secret_s}",
                f"Error vector e = {error_e}",
                f"Computing t = (A⋅s + e) mod {self.q}:",
                f"A⋅s = {As}",
                f"A⋅s + e = {As_plus_e}",
                f"t = {public_t} (mod {self.q})",
                f"Public Key: (A, t)",
                f"Private Key: s"
            ]
        }
    
    def encrypt_binary_chunk(self, binary_chunk, public_key, random_r, error_e1, error_e2):
        """Encrypt a single binary chunk (now single bit)"""
        matrix_A = public_key['A']
        public_t = public_key['t']
        
        # Convert binary chunk to integer (should be 0 or 1)
        message_bit = self.binary_to_int(binary_chunk)
        
        # Calculate r⋅A (note: r is a vector, A is matrix, so we need transpose)
        A_transpose = [[matrix_A[j][i] for j in range(len(matrix_A))] for i in range(len(matrix_A[0]))]
        rA = self.matrix_vector_mult(A_transpose, random_r)
        
        # u = r⋅A + e1 mod q
        rA_plus_e1 = self.vector_add(rA, error_e1)
        u = [self.mod_operation(val) for val in rA_plus_e1]
        
        # Calculate r⋅t
        rt = self.dot_product(random_r, public_t)
        
        # Encode bit: use large scaling to distinguish 0 from 1 clearly
        # Use q/2 as the scaling factor for bit 1, 0 for bit 0
        if message_bit == 1:
            message_encoding = self.q // 2
        else:
            message_encoding = 0
        
        # v = r⋅t + e2 + message_encoding mod q
        v_pre = rt + error_e2 + message_encoding
        v = self.mod_operation(v_pre)
        
        return {
            'u': u,
            'v': v,
            'binary_chunk': binary_chunk,
            'message_bit': message_bit,
            'message_encoding': message_encoding,
            'rA': rA,
            'rt': rt,
            'v_pre_mod': v_pre
        }
    
    def encrypt_text(self, text_message, public_key, random_r, error_e1, error_e2):
        """
        Step 2: Encrypt text message by converting to binary and processing chunks
        """
        try:
            # Convert text to binary
            binary_str = self.text_to_binary(text_message)
            
            # Calculate bits per encryption round
            bits_per_round = self.calculate_bits_per_encryption()
            
            # Split binary into chunks
            binary_chunks = self.chunk_binary(binary_str, bits_per_round)
            
            # Encrypt each chunk
            encrypted_chunks = []
            encryption_steps = [
                f"Original message: '{text_message}'",
                f"Message length: {len(text_message)} characters",
                f"Binary representation: {binary_str}",
                f"Binary length: {len(binary_str)} bits",
                f"Bits per encryption round: {bits_per_round}",
                f"Number of bits to encrypt: {len(binary_chunks)}",
                f"Binary bits: {binary_chunks}",
                "",
                "Encryption parameters:",
                f"  Random vector r = {random_r}",
                f"  Matrix A = {public_key['A']}",
                f"  Error vector e1 = {error_e1}",
                f"  Error scalar e2 = {error_e2}",
                f"  Public vector t = {public_key['t']}",
                "",
                "Encrypting each bit:"
            ]
            
            for i, chunk in enumerate(binary_chunks):
                chunk_result = self.encrypt_binary_chunk(chunk, public_key, random_r, error_e1, error_e2)
                encrypted_chunks.append(chunk_result)
                
                # Enhanced encryption steps with formulas
                encryption_steps.extend([
                    f"Bit {i+1}: '{chunk}' → bit({chunk_result['message_bit']}) → encoding({chunk_result['message_encoding']})",
                    f"  Parameters for this bit:",
                    f"    r = {random_r}",
                    f"    A = {public_key['A']}",
                    f"    e1 = {error_e1}",
                    f"    e2 = {error_e2}",
                    f"  Step 2a: u = r·A + e1 mod {self.q}",
                    f"    r·A = {chunk_result['rA']}",
                    f"    r·A + e1 = {[chunk_result['rA'][j] + error_e1[j] for j in range(len(error_e1))]}",
                    f"    u = {chunk_result['u']} (mod {self.q})",
                    f"  Step 2b: v = r·t + e2 + m⌊{self.q}/2⌋ mod {self.q}",
                    f"    r·t = {chunk_result['rt']}",
                    f"    Message encoding: {chunk_result['message_bit']} × ⌊{self.q}/2⌋ = {chunk_result['message_bit']} × {self.q // 2} = {chunk_result['message_encoding']}",
                    f"    v (before mod) = {chunk_result['rt']} + {error_e2} + {chunk_result['message_encoding']} = {chunk_result['v_pre_mod']}",
                    f"    v = {chunk_result['v']} (mod {self.q})"
                ])
            
            # Combine all ciphertexts
            combined_ciphertext = {
                'chunks': encrypted_chunks,
                'num_chunks': len(encrypted_chunks),
                'bits_per_chunk': bits_per_round,  # Now always 1
                'original_binary_length': len(binary_str)
            }
            
            return {
                'ciphertext': combined_ciphertext,
                'binary_representation': binary_str,
                'steps': encryption_steps
            }
            
        except Exception as e:
            raise ValueError(f"Encryption failed: {str(e)}")
    
    def decrypt_binary_chunk(self, chunk_ciphertext, private_key, chunk_info):
        """Decrypt a single binary chunk (now single bit)"""
        u = chunk_ciphertext['u']
        v = chunk_ciphertext['v']
        secret_s = private_key['s']
        
        # Calculate u⋅s
        us = self.dot_product(u, secret_s)
        
        # v' = v - u⋅s mod q
        v_minus_us = v - us
        v_prime = self.mod_operation(v_minus_us)
        
        # Decode bit: determine if closer to 0 or q/2
        half_q = self.q // 2
        
        # Calculate absolute distance to both possible values
        # KEY: Use simple absolute distance on the REDUCED value v_prime
        distance_to_0 = abs(v_prime - 0)  # Direct distance to 0
        distance_to_half = abs(v_prime - half_q)  # Direct distance to q/2
        
        if distance_to_0 <= distance_to_half:
            decoded_bit = 0
        else:
            decoded_bit = 1
        
        # Convert back to binary string
        recovered_binary = str(decoded_bit)
        
        return {
            'recovered_binary': recovered_binary,
            'decoded_bit': decoded_bit,
            'v_prime': v_prime,
            'us': us,
            'v_minus_us': v_minus_us,
            'distance_to_0': distance_to_0,
            'distance_to_half': distance_to_half,
            'half_q': half_q
        }
    
    def decrypt_text(self, ciphertext, private_key):
        """
        Step 3: Decrypt ciphertext back to text message
        """
        try:
            chunks = ciphertext['chunks']
            chunk_info = {
                'bits_per_chunk': ciphertext['bits_per_chunk'],
                'original_binary_length': ciphertext['original_binary_length']
            }
            
            # Decrypt each chunk
            recovered_binary_parts = []
            decryption_steps = [
                f"Decrypting {len(chunks)} bits:",
                f"Bits per encryption round: {chunk_info['bits_per_chunk']}",
                f"Original binary length: {chunk_info['original_binary_length']}",
                ""
            ]
            
            for i, chunk in enumerate(chunks):
                chunk_result = self.decrypt_binary_chunk(chunk, private_key, chunk_info)
                recovered_binary_parts.append(chunk_result['recovered_binary'])
                
                # Enhanced decryption steps with formulas
                decryption_steps.extend([
                    f"Bit {i+1}: u={chunk['u']}, v={chunk['v']}",
                    f"  Formula: v' = v - u·s mod {self.q}",
                    f"  u·s = {chunk_result['us']}",
                    f"  Calculation: v' = {chunk['v']} - {chunk_result['us']} mod {self.q}",
                    f"    v - u·s = {chunk_result['v_minus_us']}",
                    f"    v' = {chunk_result['v_prime']} (mod {self.q})",
                    f"  Formula: m = decode_bit(v')",
                    f"  Decoding: Check if v' is closer to 0 or ⌊{self.q}/2⌋ = {chunk_result['half_q']}",
                    f"    Using v' = {chunk_result['v_prime']} (the reduced value)",
                    f"    Distance to 0: |{chunk_result['v_prime']} - 0| = {chunk_result['distance_to_0']}",
                    f"    Distance to {chunk_result['half_q']}: |{chunk_result['v_prime']} - {chunk_result['half_q']}| = {chunk_result['distance_to_half']}",
                    f"  decoded_bit = {chunk_result['decoded_bit']} (closer to {'0' if chunk_result['decoded_bit'] == 0 else str(chunk_result['half_q'])})",
                    f"  recovered_binary = '{chunk_result['recovered_binary']}'"
                ])
            
            # Combine binary parts
            full_recovered_binary = ''.join(recovered_binary_parts)
            
            # Trim to original length
            if len(full_recovered_binary) > chunk_info['original_binary_length']:
                full_recovered_binary = full_recovered_binary[:chunk_info['original_binary_length']]
            
            # Convert binary back to text
            recovered_text = self.binary_to_text(full_recovered_binary)
            
            decryption_steps.extend([
                "",
                f"Combined binary: {full_recovered_binary}",
                f"Recovered text: '{recovered_text}'"
            ])
            
            return {
                'recovered_message': recovered_text,
                'recovered_binary': full_recovered_binary,
                'steps': decryption_steps
            }
            
        except Exception as e:
            raise ValueError(f"Decryption failed: {str(e)}")

# Initialize KEM instance
kem = ThreeByThreeKEM()

@app.route('/', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'message': 'Three by Three KEM Backend API - Text Message Support (Single Bit Encryption)',
        'version': '2.4.0',
        'features': ['text_encryption', 'binary_processing', 'single_bit_encryption', 'improved_reliability', 'step_by_step_execution', 'detailed_formulas', 'parameter_display', 'fixed_distance_calculation']
    })

@app.route('/api/generate-keypair', methods=['POST'])
def generate_keypair():
    try:
        data = request.get_json()
        
        # Extract parameters
        q = data.get('q', 17)
        matrix_A = data.get('matrix_A', [[2, 5, 8], [4, 1, 6], [7, 3, 0]])
        secret_s = data.get('secret_s', [1, 0, -1])
        error_e = data.get('error_e', [1, 0, 1])
        
        # Update modulus
        kem.q = q
        
        # Generate keypair
        result = kem.generate_keypair(matrix_A, secret_s, error_e)
        
        return jsonify({
            'success': True,
            'data': result
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/encrypt', methods=['POST'])
def encrypt_message():
    try:
        data = request.get_json()
        
        # Extract parameters
        q = data.get('q', 17)
        message = data.get('message', 'Hello World')
        public_key = data.get('public_key')
        random_r = data.get('random_r', [1, -1, 0])
        error_e1 = data.get('error_e1', [0, 1, -1])
        error_e2 = data.get('error_e2', 2)
        
        # Update modulus
        kem.q = q
        
        # Encrypt message (now supports text)
        result = kem.encrypt_text(message, public_key, random_r, error_e1, error_e2)
        
        return jsonify({
            'success': True,
            'data': result
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/decrypt', methods=['POST'])
def decrypt_message():
    try:
        data = request.get_json()
        
        # Extract parameters
        q = data.get('q', 17)
        ciphertext = data.get('ciphertext')
        private_key = data.get('private_key')
        
        # Update modulus
        kem.q = q
        
        # Decrypt message (now returns text)
        result = kem.decrypt_text(ciphertext, private_key)
        
        return jsonify({
            'success': True,
            'data': result
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/full-demo', methods=['POST'])
def full_demo():
    try:
        data = request.get_json()
        
        # Extract all parameters
        q = data.get('q', 17)
        matrix_A = data.get('matrix_A', [[2, 5, 8], [4, 1, 6], [7, 3, 0]])
        secret_s = data.get('secret_s', [1, 0, -1])
        error_e = data.get('error_e', [1, 0, 1])
        message = data.get('message', 'Hello World')
        random_r = data.get('random_r', [1, -1, 0])
        error_e1 = data.get('error_e1', [0, 1, -1])
        error_e2 = data.get('error_e2', 2)
        
        # Validate message
        if not isinstance(message, str) or len(message.strip()) == 0:
            raise ValueError("Message must be a non-empty string")
        
        word_count = len(message.strip().split())
        if word_count > 5:
            raise ValueError(f"Message too long: {word_count} words (max 5)")
        
        # Update modulus
        kem.q = q
        
        # Step 1: Generate keypair
        keypair_result = kem.generate_keypair(matrix_A, secret_s, error_e)
        
        # Step 2: Encrypt text message
        encrypt_result = kem.encrypt_text(message, keypair_result['public_key'], random_r, error_e1, error_e2)
        
        # Step 3: Decrypt message
        decrypt_result = kem.decrypt_text(encrypt_result['ciphertext'], keypair_result['private_key'])
        
        # Check success
        success = (message.strip() == decrypt_result['recovered_message'].strip())
        
        return jsonify({
            'success': True,
            'data': {
                'keypair': keypair_result,
                'encryption': encrypt_result,
                'decryption': decrypt_result,
                'original_message': message,
                'recovered_message': decrypt_result['recovered_message'],
                'success': success,
                'binary_info': {
                    'original_binary': encrypt_result['binary_representation'],
                    'recovered_binary': decrypt_result['recovered_binary'],
                    'bits_per_round': kem.calculate_bits_per_encryption(),
                    'total_bits': encrypt_result['ciphertext']['num_chunks']
                }
            }
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/step1-keygen', methods=['POST'])
def step1_keygen():
    """Step 1: Generate keypair only"""
    try:
        data = request.get_json()
        
        # Extract parameters
        q = data.get('q', 17)
        matrix_A = data.get('matrix_A', [[2, 5, 8], [4, 1, 6], [7, 3, 0]])
        secret_s = data.get('secret_s', [1, 0, -1])
        error_e = data.get('error_e', [1, 0, 1])
        
        # Update modulus
        kem.q = q
        
        # Generate keypair
        result = kem.generate_keypair(matrix_A, secret_s, error_e)
        
        return jsonify({
            'success': True,
            'step': 1,
            'formula': 't = A⋅s + e mod q',
            'description': 'Bob generates his public/private keypair',
            'data': result
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/step2-encrypt', methods=['POST'])
def step2_encrypt():
    """Step 2: Alice encrypts message"""
    try:
        data = request.get_json()
        
        # Extract parameters
        q = data.get('q', 17)
        message = data.get('message', 'Hello')
        public_key = data.get('public_key')
        random_r = data.get('random_r', [1, -1, 0])
        error_e1 = data.get('error_e1', [0, 1, -1])
        error_e2 = data.get('error_e2', 2)
        
        if not public_key:
            raise ValueError("Public key required. Run Step 1 first.")
        
        # Update modulus
        kem.q = q
        
        # Encrypt message
        result = kem.encrypt_text(message, public_key, random_r, error_e1, error_e2)
        
        return jsonify({
            'success': True,
            'step': 2,
            'formula': 'u = r⋅A + e1 mod q, v = r⋅t + e2 + m⌊q/2⌋ mod q',
            'description': 'Alice encrypts her message using Bob\'s public key',
            'data': result
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/step3-decrypt', methods=['POST'])
def step3_decrypt():
    """Step 3: Bob decrypts ciphertext"""
    try:
        data = request.get_json()
        
        # Extract parameters
        q = data.get('q', 17)
        ciphertext = data.get('ciphertext')
        private_key = data.get('private_key')
        
        if not ciphertext or not private_key:
            raise ValueError("Ciphertext and private key required. Run Steps 1-2 first.")
        
        # Update modulus
        kem.q = q
        
        # Decrypt message
        result = kem.decrypt_text(ciphertext, private_key)
        
        return jsonify({
            'success': True,
            'step': 3,
            'formula': 'v\' = v - u⋅s mod q, m = DecodeFromBinary(v\')',
            'description': 'Bob decrypts the ciphertext using his private key',
            'data': result
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/text-to-binary', methods=['POST'])
def text_to_binary_endpoint():
    """Helper endpoint to convert text to binary"""
    try:
        data = request.get_json()
        text = data.get('text', '')
        
        if not text:
            raise ValueError("Text parameter is required")
        
        binary_str = kem.text_to_binary(text)
        
        return jsonify({
            'success': True,
            'data': {
                'text': text,
                'binary': binary_str,
                'length': len(binary_str),
                'bytes': len(binary_str) // 8
            }
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/binary-to-text', methods=['POST'])
def binary_to_text_endpoint():
    """Helper endpoint to convert binary to text"""
    try:
        data = request.get_json()
        binary_str = data.get('binary', '')
        
        if not binary_str:
            raise ValueError("Binary parameter is required")
        
        text = kem.binary_to_text(binary_str)
        
        return jsonify({
            'success': True,
            'data': {
                'binary': binary_str,
                'text': text,
                'length': len(text)
            }
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)