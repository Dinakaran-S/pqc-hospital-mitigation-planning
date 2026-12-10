
import oqs

# Select the post-quantum algorithm
algorithm = "ML-KEM-768"

print("Starting ML-KEM test...")
print("Algorithm:", algorithm)

# Step 1: Alice generates her public-private key pair
alice = oqs.KeyEncapsulation(algorithm)

public_key = alice.generate_keypair()

print("\n[1] Key pair generated successfully")

# Step 2: Bob uses Alice's public key to create a shared secret
bob = oqs.KeyEncapsulation(algorithm)

ciphertext, bob_secret = bob.encap_secret(public_key)

print("[2] Shared secret encapsulated successfully")

# Step 3: Alice decapsulates the ciphertext
alice_secret = alice.decap_secret(ciphertext)

print("[3] Shared secret decapsulated successfully")

# Step 4: Compare both shared secrets
print("\n========== RESULTS ==========")

print("Algorithm:", algorithm)
print("Public key size:", len(public_key), "bytes")
print("Ciphertext size:", len(ciphertext), "bytes")
print("Shared secret size:", len(alice_secret), "bytes")

if alice_secret == bob_secret:
    print("Shared secrets match: YES")
    print("ML-KEM test: PASSED")
else:
    print("Shared secrets match: NO")
    print("ML-KEM test: FAILED")

# Step 5: Release resources
alice.free()
bob.free()
