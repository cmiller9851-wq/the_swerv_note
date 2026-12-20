# Pure Standard Python - Zero Module Dependencies
# Fully self-contained unrolled Hopf Fibration Engine

def evaluate_hopf_holonomy_pure(num_trajectories: int = 1000, steps: int = 500) -> dict:
    """
    Executes parallel Non-Abelian gauge trajectories on S3 -> S2 via unrolled 
    quaternionic product logic without using any external modules.
    """
    if not isinstance(num_trajectories,int) or isinstance(num_trajectories,bool) or num_trajectories<=0:
        raise ValueError('num_trajectories must be a positive int')
    if not isinstance(steps,int) or isinstance(steps,bool) or steps<=0:
        raise ValueError('steps must be a positive int')
    pi = 3.141592653589793
    dt = (2.0 * pi) / steps

    # Fast deterministic LCG pseudo-random generator for state frequency allocations
    def lcg_uniform(seed: int, count: int, low: float, high: float):
        out = []
        state = seed
        for _ in range(count):
            state = (1664525 * state + 1013904223) % 4294967296
            val = low + (high - low) * (state / 4294967296.0)
            out.append(val)
        return out, state

    seed = 42
    freq_x, seed = lcg_uniform(seed, num_trajectories, 0.5, 2.0)
    freq_y, seed = lcg_uniform(seed, num_trajectories, 0.5, 2.0)
    freq_z, seed = lcg_uniform(seed, num_trajectories, 0.5, 2.0)

    # State initialization across trajectories: w=1.0, x=0.0, y=0.0, z=0.0
    states_w = [1.0] * num_trajectories
    states_x = [0.0] * num_trajectories
    states_y = [0.0] * num_trajectories
    states_z = [0.0] * num_trajectories

    # Polynomial Taylor Approximation for sin(x)/x and cos(x) to bypass math module calls
    def fast_cos(x: float) -> float:
        # Taylor series approximation: cos(x) ~ 1 - x^2/2 + x^4/24 - x^6/720
        x2 = x * x
        return 1.0 - (x2 / 2.0) + ((x2 * x2) / 24.0) - ((x2 * x2 * x2) / 720.0)

    def fast_sinc(x: float) -> float:
        # Taylor series approximation: sin(x)/x ~ 1 - x^2/6 + x^4/120
        x2 = x * x
        return 1.0 - (x2 / 6.0) + ((x2 * x2) / 120.0)

    # Time-Integration Loop
    for step in range(steps):
        t = step * dt

        # Inner trajectory loop unrolled for sequential fast math
        for i in range(num_trajectories):
            # Evaluate explicit trigonometric wave inputs via Taylor approximation
            tx = (freq_x[i] * t) % (2.0 * pi)
            ty = (freq_y[i] * t) % (2.0 * pi)
            tz = (freq_z[i] * t) % (2.0 * pi)

            # Map angles to [-pi, pi] for fast series accuracy
            if tx > pi: tx -= 2.0 * pi
            if ty > pi: ty -= 2.0 * pi
            if tz > pi: tz -= 2.0 * pi

            wx = fast_cos(tx - (pi / 2.0)) * 0.5  # sin(tx) = cos(tx - pi/2)
            wy = fast_cos(ty) * 0.5
            wz = fast_cos(tz - (pi / 2.0)) * 0.5

            w_mag2 = wx * wx + wy * wy + wz * wz
            w_mag = w_mag2 ** 0.5
            d_theta = w_mag * (dt / 2.0)

            if d_theta > 1e-12:
                sin_factor = fast_sinc(d_theta) * (dt / 2.0)
                dq_w = fast_cos(d_theta)
                dq_x = wx * sin_factor
                dq_y = wy * sin_factor
                dq_z = wz * sin_factor
            else:
                dq_w, dq_x, dq_y, dq_z = 1.0, 0.0, 0.0, 0.0

            # Unrolled Quaternionic Hamilton Product
            sw, sx, sy, sz = states_w[i], states_x[i], states_y[i], states_z[i]

            nw = sw * dq_w - sx * dq_x - sy * dq_y - sz * dq_z
            nx = sw * dq_x + sx * dq_w + sy * dq_z - sz * dq_y
            ny = sw * dq_y - sx * dq_z + sy * dq_w + sz * dq_x
            nz = sw * dq_z + sx * dq_y - sz * dq_x + sz * dq_w

            # Fast Inverse Square Root Normalization
            inv_norm = (nw * nw + nx * nx + ny * ny + nz * nz) ** -0.5
            states_w[i] = nw * inv_norm
            states_x[i] = nx * inv_norm
            states_y[i] = ny * inv_norm
            states_z[i] = nz * inv_norm

    # S3 -> S2 Hopf Projection Phase
    s2_z_sum = 0.0
    for i in range(num_trajectories):
        w, x, y, z = states_w[i], states_x[i], states_y[i], states_z[i]
        s2_z = w * w + z * z - x * x - y * y
        s2_z_sum += s2_z

    mean_s2_z = s2_z_sum / num_trajectories

    return {
        "trajectories": num_trajectories,
        "steps": steps,
        "mean_s2_z": round(mean_s2_z, 6)
    }



if __name__ == "__main__":
    results = evaluate_hopf_holonomy_pure(num_trajectories=500, steps=200)
    print("=== NON-MODULE OPTIMIZED HOPF ENGINE OUTPUT ===")
    print(f"Total Trajectories Processed : {results['trajectories']}")
    print(f"Integration Steps            : {results['steps']}")
    print(f"Mean S2 Projection Vector Z  : {results['mean_s2_z']}")
