using System;
using System.IO;
using System.Runtime.InteropServices;

static class Lua20Runner {
    const string Lua = "LScript.dll";
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool SetDllDirectory(string path);
    [DllImport(Lua, CallingConvention = CallingConvention.Cdecl)] static extern IntPtr luaL_newstate();
    [DllImport(Lua, CallingConvention = CallingConvention.Cdecl)] static extern void luaL_openlibs(IntPtr state);
    [DllImport(Lua, CallingConvention = CallingConvention.Cdecl)] static extern int luaL_loadbuffer(IntPtr state, byte[] script, UIntPtr size, string name);
    [DllImport(Lua, CallingConvention = CallingConvention.Cdecl)] static extern int lua_pcall(IntPtr state, int args, int results, int handler);
    [DllImport(Lua, CallingConvention = CallingConvention.Cdecl)] static extern IntPtr lua_tolstring(IntPtr state, int position, IntPtr length);
    [DllImport(Lua, CallingConvention = CallingConvention.Cdecl)] static extern void lua_close(IntPtr state);

    static int Main(string[] args) {
        if (args.Length != 1) return 2;
        if (!SetDllDirectory(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "Lib"))) return 3;
        IntPtr state = luaL_newstate();
        if (state == IntPtr.Zero) return 4;
        try {
            luaL_openlibs(state);
            byte[] body = File.ReadAllBytes(args[0]);
            int result = luaL_loadbuffer(state, body, (UIntPtr)body.Length, "@" + args[0]);
            if (result == 0) result = lua_pcall(state, 0, 0, 0);
            if (result != 0) Console.Error.WriteLine(Marshal.PtrToStringAnsi(lua_tolstring(state, -1, IntPtr.Zero)));
            return result;
        } finally { lua_close(state); }
    }
}