// How Oakum's trousers and upper coat fold. Each garment was simulated offline as heavy cloth in tens of thousands
// of poses; what came out is a few dozen fold shapes a side (morph targets) and the small network here that picks
// their amounts from his pose. Portable: no Unreal types, tested by Tools/oakum_coat/test_folds.cpp.
// File: "OFLD", then int32 version, inputs, hidden, shapes, sides; floats mean[in*3], scale[in*3]; per side: scale,
// W0 (in*3 x hidden), b0, W1 (hidden x hidden), b1, W2 (hidden x shapes), b2, top (shapes).
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>

namespace OakumFolds
{
struct FTurn { double X, Y, Z, W; };

// The turn from a parent bone to its child as axis times angle, the way the network was taught. Never longer than pi.
inline void Vector(const FTurn& Parent, const FTurn& Child, float* Out)
{
	const double X = -Parent.X, Y = -Parent.Y, Z = -Parent.Z, W = Parent.W;
	double A = W * Child.X + X * Child.W + Y * Child.Z - Z * Child.Y;
	double B = W * Child.Y - X * Child.Z + Y * Child.W + Z * Child.X;
	double C = W * Child.Z + X * Child.Y - Y * Child.X + Z * Child.W;
	double D = W * Child.W - X * Child.X - Y * Child.Y - Z * Child.Z;
	if (D < 0) { A = -A; B = -B; C = -C; D = -D; }
	const double S = std::sqrt(A * A + B * B + C * C), K = S < 1e-9 ? 2. : 2. * std::atan2(S, D) / S;
	Out[0] = float(A * K); Out[1] = float(B * K); Out[2] = float(C * K);
}

class FGarment
{
public:
	int32_t Inputs = 0, Hidden = 0, Shapes = 0, Sides = 0;

	bool Load(const void* Data, size_t Bytes)
	{
		*this = FGarment();
		const uint8_t* P = static_cast<const uint8_t*>(Data);
		int32_t H[5];
		if (!P || Bytes < 24 || std::memcmp(P, "OFLD", 4)) return false;
		std::memcpy(H, P + 4, 20);
		if (H[0] != 1 || H[1] < 1 || H[1] > 256 || H[2] < 1 || H[2] > 1024 || H[3] < 1 || H[3] > 256 || H[4] < 1 || H[4] > 4) return false;
		const size_t In = size_t(H[1]) * 3, N = H[2], K = H[3];
		const size_t Side = 1 + In * N + N + N * N + N + N * K + K + K;
		if (Bytes != 24 + 4 * (2 * In + Side * H[4])) return false;
		All.resize(2 * In + Side * H[4]);
		std::memcpy(All.data(), P + 24, All.size() * 4);
		for (float V : All) if (!std::isfinite(V)) { All.clear(); return false; }
		Inputs = H[1]; Hidden = H[2]; Shapes = H[3]; Sides = H[4]; Stride = Side;
		Slow[0].assign(Inputs, 0.f); Slow[1].assign(Inputs, 0.f); X.resize(In); A.resize(N); B.resize(N); Amount.assign(K * Sides, 0.f);
		return true;
	}
	bool Ready() const { return Sides > 0; }
	void Restart() { bWarm = false; }          // after a cut, a teleport, a long pause

	// Pose: Inputs numbers. Afterwards Amount holds Sides * Shapes morph weights.
	void Step(const float* Pose, float Seconds)
	{
		if (!Ready()) return;
		for (int I = 0; I < Inputs; ++I) if (!std::isfinite(Pose[I])) return;   // keep the last good folds
		static const float Lag[2] = { .06f, .2f };
		const float* Mean = All.data(); const float* Scale = Mean + Inputs * 3;
		for (int L = 0; L < 2; ++L)
		{
			const float K = bWarm ? 1.f - std::exp(-std::max(Seconds, 0.f) / Lag[L]) : 1.f;
			for (int I = 0; I < Inputs; ++I) { Slow[L][I] += (Pose[I] - Slow[L][I]) * K; X[Inputs * (L + 1) + I] = Pose[I] - Slow[L][I]; }
		}
		bWarm = true;
		for (int I = 0; I < Inputs; ++I) X[I] = Pose[I];
		// A pose far outside anything taught gets the folds of the nearest one that was
		for (int I = 0; I < Inputs * 3; ++I) X[I] = std::min(std::max((X[I] - Mean[I]) / Scale[I], -5.f), 5.f);
		for (int S = 0; S < Sides; ++S)
		{
			const float* P = All.data() + Inputs * 6 + Stride * S; const float Gain = *P++;
			Layer(X, P, A, true); Layer(A, P, B, true);
			std::vector<float>& O = Out; O.resize(Shapes); Layer(B, P, O, false);
			for (int K = 0; K < Shapes; ++K) Amount[S * Shapes + K] = std::min(std::max(O[K] * Gain / P[K], -1.f), 1.f);   // 1 = the largest the shape was ever used
		}
	}
	std::vector<float> Amount;

private:
	static void Layer(const std::vector<float>& In, const float*& P, std::vector<float>& O, bool Bend)
	{
		const size_t N = In.size(), M = O.size();
		std::fill(O.begin(), O.end(), 0.f);
		for (size_t I = 0; I < N; ++I, P += M) for (size_t J = 0; J < M; ++J) O[J] += In[I] * P[J];
		for (size_t J = 0; J < M; ++J) { O[J] += P[J]; if (Bend) O[J] = std::tanh(O[J]); }
		P += M;
	}
	std::vector<float> All, X, A, B, Out, Slow[2];
	size_t Stride = 0;
	bool bWarm = false;
};
}
