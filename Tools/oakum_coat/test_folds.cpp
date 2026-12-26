// g++ -O2 -std=c++17 -I Source/Torrid Tools/oakum_coat/test_folds.cpp -o /tmp/test_folds && /tmp/test_folds [garment.ofld reference.bin]
// Without files: checks on a made-up network. With files: the same numbers as the Python that taught it, and the time a frame.
#include "OakumFolds.h"
#include <chrono>
#include <cstdio>
#include <fstream>
#include <iterator>
#include <random>
static int Bad = 0;
static void Check(bool Ok, const char* What) { std::printf("%s %s\n", Ok ? "ok  " : "FAIL", What); Bad += !Ok; }
static std::vector<char> Read(const char* F) { std::ifstream S(F, std::ios::binary); return { std::istreambuf_iterator<char>(S), {} }; }
int main(int N, char** V)
{
	using namespace OakumFolds;
	float R[3]; const double H = std::sin(.35), C = std::cos(.35);
	Vector({ 0,0,0,1 }, { H,0,0,C }, R); Check(std::fabs(R[0] - .7f) < 1e-5 && std::fabs(R[1]) < 1e-6, "a turn of .7 about x");
	Vector({ 0,0,0,1 }, { -H,0,0,-C }, R); Check(std::fabs(R[0] - .7f) < 1e-5, "the same turn, written with the other sign");
	Vector({ 0,H,0,C }, { 0,H,0,C }, R); Check(std::fabs(R[0]) + std::fabs(R[1]) + std::fabs(R[2]) < 1e-6, "no turn between equal bones");

	const int In = 4, Hd = 8, K = 3; std::vector<float> F; std::mt19937 G(1); std::normal_distribution<float> D(0, .5f);
	for (int I = 0; I < In * 3; ++I) F.push_back(0); for (int I = 0; I < In * 3; ++I) F.push_back(1);
	for (int S = 0; S < 2; ++S) { F.push_back(1); for (int I = 0; I < In * 3 * Hd + Hd + Hd * Hd + Hd + Hd * K + K; ++I) F.push_back(D(G)); for (int I = 0; I < K; ++I) F.push_back(4); }
	std::vector<char> B(24 + F.size() * 4); int32_t Hh[5] = { 1, In, Hd, K, 2 }; std::memcpy(B.data(), "OFLD", 4); std::memcpy(B.data() + 4, Hh, 20); std::memcpy(B.data() + 24, F.data(), F.size() * 4);
	FGarment A; Check(A.Load(B.data(), B.size()), "a whole file loads"); FGarment E;
	Check(!E.Load(B.data(), B.size() - 4) && !E.Ready(), "a cut file is refused"); Check(!E.Load(nullptr, 0), "no file is refused");
	{ auto Q = B; float Nan = NAN; std::memcpy(Q.data() + 200, &Nan, 4); Check(!E.Load(Q.data(), Q.size()) && !E.Ready(), "a file with a bad number is refused"); }
	float P[4] = { .1f,.2f,-.3f,.4f }; for (int I = 0; I < 200; ++I) A.Step(P, 1 / 60.f); auto Rest = A.Amount;
	A.Restart(); A.Step(P, 1 / 60.f); float M = 0; for (size_t I = 0; I < Rest.size(); ++I) M = std::max(M, std::fabs(Rest[I] - A.Amount[I])); Check(M < 1e-5, "a restart lands on the folds of standing still");
	float Q[4] = { NAN,0,0,0 }; A.Step(Q, 1 / 60.f); Check(A.Amount == A.Amount && std::isfinite(A.Amount[0]), "a broken pose keeps the last folds");
	float W[4] = { 900,-900,900,-900 }; A.Step(W, 1 / 60.f); bool Ok = true; for (float X : A.Amount) Ok &= std::fabs(X) <= 1.f; Check(Ok, "a mad pose stays within what was taught");
	auto Run = [&](int Fps) { FGarment T; T.Load(B.data(), B.size()); for (int I = 0; I <= Fps; ++I) { float S = std::sin(3.f * I / Fps); float X[4] = { S,-S,.5f * S,0 }; T.Step(X, 1.f / Fps); } return T.Amount; };
	auto S30 = Run(30), S144 = Run(144); M = 0; for (size_t I = 0; I < S30.size(); ++I) M = std::max(M, std::fabs(S30[I] - S144[I])); std::printf("     30 against 144 frames a second: %.3f\n", M); Check(M < .06, "the frame rate hardly matters");

	if (N > 2)
	{
		auto L = Read(V[1]), T = Read(V[2]); FGarment Real; Check(Real.Load(L.data(), L.size()), "the real garment loads"); if (!Real.Ready()) return 1;
		int32_t Frames; std::memcpy(&Frames, T.data(), 4); const float* X = reinterpret_cast<const float*>(T.data() + 4); const size_t Row = Real.Inputs + size_t(Real.Shapes) * Real.Sides; M = 0;
		auto T0 = std::chrono::steady_clock::now();
		for (int I = 0; I < Frames; ++I) { Real.Step(X + I * Row, 1 / 60.f); for (int J = 0; J < Real.Shapes * Real.Sides; ++J) M = std::max(M, std::fabs(Real.Amount[J] - X[I * Row + Real.Inputs + J])); }
		std::printf("     worst difference from Python %.5f, %.1f microseconds a frame\n", M, std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - T0).count() / Frames); Check(M < 2e-3, "the same amounts as Python");
	}
	std::printf(Bad ? "%d failed\n" : "all passed\n", Bad); return Bad != 0;
}
