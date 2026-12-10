# ML-KEM Benchmark Methodology

## 1. Objective

The objective of this experiment is to compare the execution performance of three standardized ML-KEM parameter sets:

- ML-KEM-512
- ML-KEM-768
- ML-KEM-1024

The experiment measures key generation, encapsulation and decapsulation times using the Open Quantum Safe `liboqs` library.

## 2. Experimental Environment

### Hardware

| Component | Specification |
|---|---|
| Processor | AMD Ryzen 7 5800H with Radeon Graphics |
| CPU Architecture | x86-64 |
| Operating System | Windows 11 |
| System Architecture | 64-bit |

### Software

| Component | Version |
|---|---|
| Python | 3.14.10 |
| liboqs | 0.16.0 |
| liboqs-python | 0.16.0.2 |
| CMake | 4.5.1 |
| Microsoft C/C++ Compiler | 19.52.37032 |
| Matplotlib | 3.11.2 |
| NumPy | 2.5.5 |
| Build Configuration | Debug |

## 3. Benchmark Configuration

The following configuration was used:

| Parameter | Value |
|---|---:|
| Algorithms tested | 3 |
| Warmup iterations per algorithm | 5 |
| Measured iterations per algorithm | 100 |
| Total measured iterations | 300 |
| Timing function | `time.perf_counter_ns()` |
| Timing unit | Microseconds (µs) |

Each algorithm was tested for key generation, encapsulation and decapsulation.

## 4. Operations Measured

### 4.1 Key Generation

Measures the time required to generate a public-private key pair using the selected ML-KEM parameter set.

### 4.2 Encapsulation

Measures the time required to generate a shared secret and ciphertext using the recipient's public key.

### 4.3 Decapsulation

Measures the time required by the recipient to recover the shared secret from the ciphertext using the private key.

## 5. Correctness Verification

For every measured iteration:

1. A key pair was generated.
2. A shared secret was encapsulated using the public key.
3. The ciphertext was decapsulated using the corresponding private key.
4. Both shared secrets were compared.

All 300 measured iterations passed the shared-secret equality check.

## 6. Preliminary Benchmark Results

The following results were obtained from the initial benchmark run.

### 6.1 Mean Execution Time

| Algorithm | Key Generation (µs) | Encapsulation (µs) | Decapsulation (µs) |
|---|---:|---:|---:|
| ML-KEM-512 | 138.56 | 178.07 | 224.41 |
| ML-KEM-768 | 220.49 | 261.65 | 319.43 |
| ML-KEM-1024 | 309.80 | 357.35 | 425.47 |

### 6.2 Median Execution Time

| Algorithm | Key Generation (µs) | Encapsulation (µs) | Decapsulation (µs) |
|---|---:|---:|---:|
| ML-KEM-512 | 139.55 | 179.60 | 226.40 |
| ML-KEM-768 | 218.20 | 259.45 | 316.90 |
| ML