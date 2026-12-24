// Injects a real Windows touch contact (InjectTouchInput), the way a touchscreen driver would.
using System;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;

public static class Touch {
  [StructLayout(LayoutKind.Sequential)] public struct POINT { public int x, y; }
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int left, top, right, bottom; }
  [StructLayout(LayoutKind.Sequential)] public struct POINTER_INFO {
    public int pointerType; public uint pointerId, frameId, pointerFlags; public IntPtr sourceDevice, hwndTarget;
    public POINT ptPixelLocation, ptHimetricLocation, ptPixelLocationRaw, ptHimetricLocationRaw;
    public uint dwTime, historyCount; public int InputData; public uint dwKeyStates; public ulong PerformanceCount; public int ButtonChangeType;
  }
  [StructLayout(LayoutKind.Sequential)] public struct POINTER_TOUCH_INFO {
    public POINTER_INFO pointerInfo; public uint touchFlags, touchMask; public RECT rcContact, rcContactRaw; public uint orientation, pressure;
  }
  [DllImport("user32.dll", SetLastError = true)] static extern bool InitializeTouchInjection(uint maxCount, uint mode);
  [DllImport("user32.dll", SetLastError = true)] static extern bool InjectTouchInput(uint count, [In] POINTER_TOUCH_INFO[] contacts);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern IntPtr FindWindowW(string cls, string title);
  [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetWindowTextW(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassNameW(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] static extern IntPtr WindowFromPoint(POINT p);
  [DllImport("user32.dll")] static extern bool SetProcessDpiAwarenessContext(IntPtr c);
  [DllImport("user32.dll")] public static extern int GetSystemMetrics(int i);

  public static void Init() {
    SetProcessDpiAwarenessContext((IntPtr)(-4));
    if (!InitializeTouchInjection(1, 1)) throw new Exception("InitializeTouchInjection " + Marshal.GetLastWin32Error());
  }
  public static int[] Rect(string title) {
    IntPtr h = FindWindowW(null, title); RECT r; if (h == IntPtr.Zero || !GetWindowRect(h, out r)) return null;
    return new[] { r.left, r.top, r.right, r.bottom };
  }
  static string Name(IntPtr h) { var t = new StringBuilder(200); var c = new StringBuilder(200); GetWindowTextW(h, t, 200); GetClassNameW(h, c, 200); return "'" + t + "' {" + c + "}"; }
  public static string Foreground() { return Name(GetForegroundWindow()); }
  public static string At(int x, int y) { return Name(WindowFromPoint(new POINT { x = x, y = y })); }

  static POINTER_TOUCH_INFO Contact(int x, int y, uint flags) {
    var c = new POINTER_TOUCH_INFO();
    c.pointerInfo.pointerType = 2; c.pointerInfo.pointerId = 0; c.pointerInfo.pointerFlags = flags;
    c.pointerInfo.ptPixelLocation = new POINT { x = x, y = y };
    c.touchMask = 7; c.orientation = 90; c.pressure = 32000;
    c.rcContact = new RECT { left = x - 4, top = y - 4, right = x + 4, bottom = y + 4 };
    return c;
  }
  static void Send(POINTER_TOUCH_INFO c, string what) {
    if (!InjectTouchInput(1, new[] { c })) throw new Exception(what + ": InjectTouchInput " + Marshal.GetLastWin32Error());
  }
  // INRANGE 2, INCONTACT 4, DOWN 0x10000, UPDATE 0x20000, UP 0x40000
  public static void Hold(int x, int y, int ms) {
    Send(Contact(x, y, 0x10006), "down");
    for (int t = 0; t < ms; t += 20) { Thread.Sleep(20); Send(Contact(x, y, 0x20006), "update"); }
    Send(Contact(x, y, 0x40000), "up");
  }
}
