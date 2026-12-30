// Stands in for the real header when tools/test_xplane.cpp is built on something other than Windows.
#pragma once
#define __declspec(x)
typedef void* HMODULE;
inline HMODULE GetModuleHandleA(const char*) { return 0; }
inline void* GetProcAddress(HMODULE, const char*) { return 0; }
