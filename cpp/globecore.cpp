// Globe Craft — native core.
//
// Plain C ABI so Python can load it with ctypes: no Python headers and no
// pybind11, so nothing has to match a CPython ABI version.
//
// Built for Android with the NDK (tools/build_native.sh) and for desktop with
// any C++17 compiler.

#include <cmath>
#include <cstdint>
#include <utility>
#include <vector>

namespace {

inline uint32_t hash3(int x, int y, int z) {
    uint32_t h = static_cast<uint32_t>(x) * 374761393u;
    h += static_cast<uint32_t>(y) * 668265263u;
    h += static_cast<uint32_t>(z) * 2246822519u;
    h = (h ^ (h >> 13)) * 1274126177u;
    return h ^ (h >> 16);
}

inline float rand01(int x, int y, int z) {
    return static_cast<float>(hash3(x, y, z) & 0x00FFFFFFu) / 16777215.0f;
}

inline float smoothstep01(float t) { return t * t * (3.0f - 2.0f * t); }
inline float lerp(float a, float b, float t) { return a + (b - a) * t; }

struct Vec3 { float x, y, z; };

inline Vec3 normalize(Vec3 v) {
    const float len = std::sqrt(v.x * v.x + v.y * v.y + v.z * v.z);
    if (len < 1e-6f) return Vec3{0.0f, 1.0f, 0.0f};
    return Vec3{v.x / len, v.y / len, v.z / len};
}

inline Vec3 midpoint(Vec3 a, Vec3 b) {
    return normalize(Vec3{(a.x + b.x) * 0.5f, (a.y + b.y) * 0.5f, (a.z + b.z) * 0.5f});
}

inline uint64_t edge_key(int a, int b) {
    const uint32_t lo = static_cast<uint32_t>(a < b ? a : b);
    const uint32_t hi = static_cast<uint32_t>(a < b ? b : a);
    return (static_cast<uint64_t>(hi) << 32) | lo;
}

float value_noise(float x, float y, float z) {
    const int xi = static_cast<int>(std::floor(x));
    const int yi = static_cast<int>(std::floor(y));
    const int zi = static_cast<int>(std::floor(z));
    const float u = smoothstep01(x - static_cast<float>(xi));
    const float v = smoothstep01(y - static_cast<float>(yi));
    const float w = smoothstep01(z - static_cast<float>(zi));

    const float c000 = rand01(xi, yi, zi);
    const float c100 = rand01(xi + 1, yi, zi);
    const float c010 = rand01(xi, yi + 1, zi);
    const float c110 = rand01(xi + 1, yi + 1, zi);
    const float c001 = rand01(xi, yi, zi + 1);
    const float c101 = rand01(xi + 1, yi, zi + 1);
    const float c011 = rand01(xi, yi + 1, zi + 1);
    const float c111 = rand01(xi + 1, yi + 1, zi + 1);

    const float x00 = lerp(c000, c100, u);
    const float x10 = lerp(c010, c110, u);
    const float x01 = lerp(c001, c101, u);
    const float x11 = lerp(c011, c111, u);
    return lerp(lerp(x00, x10, v), lerp(x01, x11, v), w);
}

}  // namespace

extern "C" {

int gc_version(void) { return 10000; }

float gc_fbm(float x, float y, float z, int octaves) {
    if (octaves < 1) octaves = 1;
    if (octaves > 8) octaves = 8;
    float amplitude = 0.5f;
    float frequency = 1.0f;
    float sum = 0.0f;
    float total = 0.0f;
    for (int i = 0; i < octaves; ++i) {
        sum += amplitude * value_noise(x * frequency, y * frequency, z * frequency);
        total += amplitude;
        frequency *= 2.0f;
        amplitude *= 0.5f;
    }
    return total > 0.0f ? sum / total : 0.0f;
}

// Radius of the terrain in one direction.
float gc_height(float x, float y, float z, float radius) {
    const Vec3 d = normalize(Vec3{x, y, z});
    const float continents = gc_fbm(d.x * 1.7f, d.y * 1.7f, d.z * 1.7f, 4);
    const float detail = gc_fbm(d.x * 5.3f + 11.0f, d.y * 5.3f, d.z * 5.3f, 3);
    const float ridges = gc_fbm(d.x * 11.0f - 4.0f, d.y * 11.0f, d.z * 11.0f, 2);

    float height = (continents - 0.5f) * 2.0f * 22.0f;
    height += (detail - 0.5f) * 7.0f;
    height += (ridges - 0.5f) * 3.0f;
    if (height < 0.0f) height *= 1.6f;
    return radius + height;
}

// Heights for many directions at once: dirs holds 3 floats per direction.
int gc_heights(const float* dirs, int count, float radius, float* out) {
    if (!dirs || !out || count < 0) return 0;
    for (int i = 0; i < count; ++i) {
        out[i] = gc_height(dirs[i * 3], dirs[i * 3 + 1], dirs[i * 3 + 2], radius);
    }
    return count;
}

// Icosphere as a triangle soup: 9 floats per triangle.
// Returns the number of floats written, or -1 if the buffer is too small.
int gc_icosphere(int detail, float* out_vertices, int max_floats) {
    if (!out_vertices || max_floats <= 0) return -1;
    if (detail < 0) detail = 0;
    if (detail > 6) detail = 6;

    const float t = (1.0f + std::sqrt(5.0f)) * 0.5f;
    std::vector<Vec3> vertices = {
        normalize(Vec3{-1, t, 0}), normalize(Vec3{1, t, 0}),
        normalize(Vec3{-1, -t, 0}), normalize(Vec3{1, -t, 0}),
        normalize(Vec3{0, -1, t}), normalize(Vec3{0, 1, t}),
        normalize(Vec3{0, -1, -t}), normalize(Vec3{0, 1, -t}),
        normalize(Vec3{t, 0, -1}), normalize(Vec3{t, 0, 1}),
        normalize(Vec3{-t, 0, -1}), normalize(Vec3{-t, 0, 1}),
    };

    std::vector<int> faces = {
        0, 11, 5, 0, 5, 1, 0, 1, 7, 0, 7, 10, 0, 10, 11,
        1, 5, 9, 5, 11, 4, 11, 10, 2, 10, 7, 6, 7, 1, 8,
        3, 9, 4, 3, 4, 2, 3, 2, 6, 3, 6, 8, 3, 8, 9,
        4, 9, 5, 2, 4, 11, 6, 2, 10, 8, 6, 7, 9, 8, 1,
    };

    for (int level = 0; level < detail; ++level) {
        std::vector<int> next;
        next.reserve(faces.size() * 4);
        std::vector<std::pair<uint64_t, int>> cache;
        cache.reserve(faces.size());

        auto mid = [&](int a, int b) -> int {
            const uint64_t key = edge_key(a, b);
            for (const auto& entry : cache) {
                if (entry.first == key) return entry.second;
            }
            const int index = static_cast<int>(vertices.size());
            vertices.push_back(midpoint(vertices[a], vertices[b]));
            cache.emplace_back(key, index);
            return index;
        };

        for (size_t i = 0; i + 2 < faces.size(); i += 3) {
            const int a = faces[i], b = faces[i + 1], c = faces[i + 2];
            const int ab = mid(a, b), bc = mid(b, c), ca = mid(c, a);
            const int tri[12] = {a, ab, ca, b, bc, ab, c, ca, bc, ab, bc, ca};
            next.insert(next.end(), tri, tri + 12);
        }
        faces.swap(next);
    }

    const int triangle_count = static_cast<int>(faces.size() / 3);
    if (triangle_count * 9 > max_floats) return -1;

    int written = 0;
    for (int i = 0; i < triangle_count; ++i) {
        for (int k = 0; k < 3; ++k) {
            const Vec3& v = vertices[faces[i * 3 + k]];
            out_vertices[written++] = v.x;
            out_vertices[written++] = v.y;
            out_vertices[written++] = v.z;
        }
    }
    return written;
}

}  // extern "C"
