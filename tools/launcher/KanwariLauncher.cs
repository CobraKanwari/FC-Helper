// Zero-arg launcher for taskbar pins. Always starts pythonw_host + bootstrap.pyw.
// Build via scripts/build_taskbar_launcher.ps1
using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Windows.Forms;

namespace KanwariFCHelper
{
    static class Program
    {
        [STAThread]
        static int Main(string[] args)
        {
            try
            {
                string runtimeDir = AppDomain.CurrentDomain.BaseDirectory.TrimEnd(
                    Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
                string host = Path.Combine(runtimeDir, "pythonw_host.exe");
                string bootstrap = Path.Combine(runtimeDir, "bootstrap.pyw");
                string homeFile = Path.Combine(runtimeDir, "python_home.txt");

                if (!File.Exists(host))
                {
                    MessageBox.Show(
                        "pythonw_host.exe fehlt in:\n" + runtimeDir +
                        "\n\nBitte Start.bat einmal ausführen oder build_taskbar_launcher.ps1 starten.",
                        "Kanwari FC Helper",
                        MessageBoxButtons.OK,
                        MessageBoxIcon.Error);
                    return 1;
                }
                if (!File.Exists(bootstrap))
                {
                    MessageBox.Show(
                        "bootstrap.pyw fehlt in:\n" + runtimeDir,
                        "Kanwari FC Helper",
                        MessageBoxButtons.OK,
                        MessageBoxIcon.Error);
                    return 1;
                }

                string pythonHome = "";
                if (File.Exists(homeFile))
                {
                    pythonHome = File.ReadAllText(homeFile, Encoding.ASCII).Trim();
                }

                // Project root = .../Kanwari FC Helper (runtime is tools/runtime)
                string root = Path.GetFullPath(Path.Combine(runtimeDir, "..", ".."));

                var psi = new ProcessStartInfo();
                psi.FileName = host;
                psi.Arguments = "\"" + bootstrap + "\"";
                psi.WorkingDirectory = root;
                psi.UseShellExecute = false;
                psi.CreateNoWindow = true;

                // ProcessStartInfo.Environment is the live env block for the child.
                if (!string.IsNullOrEmpty(pythonHome))
                {
                    psi.Environment["PYTHONHOME"] = pythonHome;
                }
                string src = Path.Combine(root, "src");
                string existing = "";
                try { existing = psi.Environment["PYTHONPATH"] ?? ""; } catch { }
                if (string.IsNullOrEmpty(existing))
                    psi.Environment["PYTHONPATH"] = src;
                else if (existing.IndexOf(src, StringComparison.OrdinalIgnoreCase) < 0)
                    psi.Environment["PYTHONPATH"] = src + ";" + existing;

                Process.Start(psi);
                return 0;
            }
            catch (Exception ex)
            {
                MessageBox.Show(
                    "Start fehlgeschlagen:\n" + ex.Message,
                    "Kanwari FC Helper",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error);
                return 1;
            }
        }
    }
}
