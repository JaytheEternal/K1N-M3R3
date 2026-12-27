// Kinmere.cs -- the small starter Kinmere.exe (proofwork/spec-START.md, part C): runs gpu\start.py with the Python beside it.
using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Reflection;
using System.Text;
using System.Windows.Forms;

[assembly: AssemblyTitle("Kinmere")]
[assembly: AssemblyProduct("Kinmere")]

static class Starter
{
    // One argument, quoted the way Windows programs read it back.
    static string Quote(string a)
    {
        var s = new StringBuilder("\"");
        int slashes = 0;
        foreach (char c in a)
        {
            if (c == '\\') { slashes++; continue; }
            s.Append('\\', c == '"' ? 2 * slashes + 1 : slashes);
            slashes = 0;
            s.Append(c);
        }
        return s.Append('\\', 2 * slashes).Append('"').ToString();
    }

    // A small sign until Kinmere's own window is there (about ten seconds): the first start has to prepare the graphics card.
    static void Wait(Process p)
    {
        Application.EnableVisualStyles();
        var form = new Form { Text = "Kinmere", ClientSize = new Size(420, 90), FormBorderStyle = FormBorderStyle.FixedSingle, MaximizeBox = false,
                              MinimizeBox = false, StartPosition = FormStartPosition.CenterScreen, BackColor = Color.FromArgb(24, 24, 24) };
        form.Controls.Add(new Label { Text = "Kinmere is starting. A small world is being made...", ForeColor = Color.White, Dock = DockStyle.Fill,
                                      TextAlign = ContentAlignment.MiddleCenter, Font = new Font("Segoe UI", 11f) });
        var timer = new Timer { Interval = 200 };
        timer.Tick += delegate
        {
            p.Refresh();
            if (p.HasExited || p.MainWindowHandle != IntPtr.Zero) form.Close();
        };
        timer.Start();
        Application.Run(form);
        timer.Stop();
    }

    [STAThread]
    static int Main(string[] args)
    {
        string home = AppDomain.CurrentDomain.BaseDirectory;
        string python = Path.Combine(home, "python", "pythonw.exe"), start = Path.Combine(home, "gpu", "start.py");
        if (!File.Exists(python) || !File.Exists(start))
        {
            MessageBox.Show("Kinmere.exe needs the folders \"python\" and \"gpu\" beside it.\n\nIf you opened it inside the zip file, "
                            + "unpack the whole zip first and start it from there.", "Kinmere");
            return 1;
        }
        var line = new StringBuilder("-E -s -B " + Quote(start));
        foreach (string a in args) line.Append(' ').Append(Quote(a));
        try
        {
            var p = Process.Start(new ProcessStartInfo(python, line.ToString()) { UseShellExecute = false, WorkingDirectory = home });
            Wait(p);
            p.WaitForExit();
            return p.ExitCode;
        }
        catch (Exception e)
        {
            MessageBox.Show("Kinmere could not start:\n\n" + e.Message, "Kinmere");
            return 1;
        }
    }
}
