// The magic staff's glass ball: looks into the ball along the bent view ray and adds up the light of a slow whirl at 12 depths,
// with etched runes on the outside. Same sum as marble_mat() in src/staff.py. Out: light in rgb, 1 on an etched line in a.
// In: LocalPos (cm), ViewDir (local, from the camera inward), Centre (cm), Radius (cm), Deep, Lit, Signs, Rune (texture), T (seconds x speed)
struct Fn
{
    float3 hash(float3 p)
    {
        p = frac(p * float3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33);
        return frac((p.xxy + p.yxx) * p.zyx);
    }
    float noise(float3 p)      // gradient noise, 0 to 1, middle 0.5
    {
        float3 i = floor(p); float3 f = p - i; float3 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0); float4 a; float4 b;
        a.x = dot(hash(i) * 2.0 - 1.0, f);
        a.y = dot(hash(i + float3(1, 0, 0)) * 2.0 - 1.0, f - float3(1, 0, 0));
        a.z = dot(hash(i + float3(0, 1, 0)) * 2.0 - 1.0, f - float3(0, 1, 0));
        a.w = dot(hash(i + float3(1, 1, 0)) * 2.0 - 1.0, f - float3(1, 1, 0));
        b.x = dot(hash(i + float3(0, 0, 1)) * 2.0 - 1.0, f - float3(0, 0, 1));
        b.y = dot(hash(i + float3(1, 0, 1)) * 2.0 - 1.0, f - float3(1, 0, 1));
        b.z = dot(hash(i + float3(0, 1, 1)) * 2.0 - 1.0, f - float3(0, 1, 1));
        b.w = dot(hash(i + float3(1, 1, 1)) * 2.0 - 1.0, f - float3(1, 1, 1));
        float4 c = lerp(a, b, u.z); float2 d = lerp(c.xy, c.zw, u.y);
        return 0.5 + 0.5 * lerp(d.x, d.y, u.x);
    }
    float up(float v, float lo, float hi) { return smoothstep(lo, hi, v); }
    float down(float v, float hi, float lo) { return 1.0 - smoothstep(lo, hi, v); }
    float ringline(float q, float c, float w) { return down(abs(q - c), w, w * 0.5); }
    float frame(float x, float z)      // the dashed ring round the rune
    {
        float q = sqrt(x * x + z * z);
        float tick = down(frac(atan2(x, z) * 26.0 / 6.2831853), 0.10, 0.06) * step(0.585, q) * step(q, 0.655);
        return saturate(max(max(ringline(q, 0.585, 0.0075), ringline(q, 0.655, 0.0075)), tick));
    }
};
Fn F;
float3 P = (LocalPos - Centre) / Radius; P.y = -P.y;
float3 I = ViewDir; I.y = -I.y; I = normalize(I);
float3 N = normalize(P);
float NI = dot(N, I); float eta = 0.8; float k = 1.0 - eta * eta * (1.0 - NI * NI);
float3 R = normalize(eta * I - (eta * NI + sqrt(max(k, 0.0))) * N);
float chord = -2.0 * dot(R, N); float sum = 0.0; float thru = 1.0;
for (int s = 0; s < 12; s++)
{
    float3 p = N + R * (chord * (float(s) + 0.35) / 12.0); float rad = length(p);
    float w = (1.15 - rad) * 4.6 + T; float cw = cos(w); float sw = sin(w);
    float3 q = float3(p.x * cw - p.y * sw, p.x * sw + p.y * cw, p.z * 1.9) * 0.95 + 7.3;
    q += 0.30 * sin(q.yzx * 2.7 + float3(0.4, 1.9, 3.1) + T * 0.5) + 0.12 * sin(q.zxy * 5.9);
    float n = (F.noise(q) + 0.45 * F.noise(q * 2.0 + 11.7)) / 1.45;
    float fold = F.down(abs(n - 0.5), 0.028, 0.0);
    float haze = F.up(n, 0.50, 0.78);
    float3 cell = floor(p * 4.2 + 31.0); float3 dotp = cell + 0.25 + 0.5 * F.hash(cell);
    float spark = F.down(length(p * 4.2 + 31.0 - dotp), 0.085, 0.03);
    float core = F.down(rad, 0.42, 0.0); float inside = F.down(rad, 0.97, 0.80);
    float e = (fold * fold * 0.80 + haze * 0.13 + spark * 1.1 + core * core * 0.85) * inside;
    sum += e * thru; thru *= 0.90 - saturate(e) * 0.22;
}
float A = saturate(sum * 0.5); float hot = F.up(A, 0.42, 1.0);
float3 col = lerp(0.35 * Deep, Lit, F.up(A, 0.0, 0.62));
col = lerp(col, 0.35 + 0.75 * Lit, 0.85 * hot);
float third = 6.2831853 / Signs;
float da = (frac(atan2(P.x, -P.y) / third + 0.5) - 0.5) * third;
float X = sqrt(P.x * P.x + P.y * P.y) * sin(da);
float2 uv = float2(X, -P.z) / 1.48 + 0.5; float2 off = float2(-0.018, -0.024) / 1.48;
float cut = saturate(max(smoothstep(0.35, 0.65, Texture2DSampleLevel(Rune, RuneSampler, uv, 0.0).r), F.frame(X, P.z)));
float shade = saturate(max(smoothstep(0.35, 0.65, Texture2DSampleLevel(Rune, RuneSampler, uv + off, 0.0).r), F.frame(X - 0.018, P.z + 0.024))) * (1.0 - cut);
float back = saturate(max(smoothstep(0.35, 0.65, Texture2DSampleLevel(Rune, RuneSampler, uv + float2(0.010, 0.012) / 1.48, 0.0).r), F.frame(X + 0.010, P.z - 0.012)));
col *= 1.0 - 0.65 * shade;
col = lerp(col, 0.16 + 0.50 * Lit, 0.42 * cut);
col = lerp(col, 0.45 + 0.50 * Lit, 0.8 * cut * (1.0 - back));
return float4(col, cut);
