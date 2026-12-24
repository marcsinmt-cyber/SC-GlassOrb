// A stand-in for the game: the active window, which does with the mouse what games do.
// FakeGame.exe clip|capture|raw|load|all
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;

class FakeGame : Form {
  [StructLayout(LayoutKind.Sequential)] struct RAWINPUTDEVICE { public ushort page, usage; public uint flags; public IntPtr target; }
  [DllImport("user32.dll", SetLastError = true)] static extern bool RegisterRawInputDevices(RAWINPUTDEVICE[] d, uint n, uint size);
  [DllImport("user32.dll")] static extern IntPtr SetCapture(IntPtr h);
  readonly string mode;
  bool Has(string m) { return mode == m || mode == "all"; }
  FakeGame(string mode) {
    this.mode = mode; Text = "Fake Game"; FormBorderStyle = FormBorderStyle.None; StartPosition = FormStartPosition.Manual;
    Bounds = new Rectangle(0, 910, 1920, 170); BackColor = Color.DarkBlue;
  }
  protected override void OnShown(EventArgs e) {
    base.OnShown(e); Activate();
    if (Has("raw")) {
      // 0x30 = RIDEV_NOLEGACY, 0x200 = RIDEV_CAPTUREMOUSE
      bool ok = RegisterRawInputDevices(new[] { new RAWINPUTDEVICE { page = 1, usage = 2, flags = 0x230, target = Handle } }, 1, (uint)Marshal.SizeOf(typeof(RAWINPUTDEVICE)));
      Text = "Fake Game raw " + ok;
    }
    var t = new System.Windows.Forms.Timer { Interval = 10 };
    t.Tick += (s, a) => {
      if (Has("clip")) { Cursor.Clip = Bounds; Cursor.Position = new Point(960, 990); }
      if (Has("capture")) SetCapture(Handle);
    };
    t.Start();
    if (Has("load")) {
      System.Diagnostics.Process.GetCurrentProcess().PriorityClass = System.Diagnostics.ProcessPriorityClass.High;
      for (int i = 0; i < Environment.ProcessorCount; i++) new Thread(() => { while (true) { } }) { IsBackground = true }.Start();
    }
  }
  [STAThread] static void Main(string[] a) { Application.Run(new FakeGame(a[0])); }
}
