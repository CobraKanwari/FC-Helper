// Set AppUserModel properties on a .lnk or HWND (for taskbar pin relaunch).
// Build: csc /nologo /out:..\SetShellProps.exe ShellProps.cs
using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
using System.Text;

// IPersistFile is in System.Runtime.InteropServices.ComTypes

namespace KanwariShellProps
{
    [StructLayout(LayoutKind.Sequential, Pack = 4)]
    public struct PROPERTYKEY
    {
        public Guid fmtid;
        public uint pid;
    }

    [StructLayout(LayoutKind.Sequential)]
    public struct PropVariant
    {
        public ushort vt;
        public ushort w1, w2, w3;
        public IntPtr pointerValue;
        // extra space for union
        public IntPtr pad1, pad2;
    }

    [ComImport, Guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99"),
     InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    public interface IPropertyStore
    {
        uint GetCount(out uint cProps);
        uint GetAt(uint iProp, out PROPERTYKEY pkey);
        uint GetValue(ref PROPERTYKEY key, out PropVariant pv);
        uint SetValue(ref PROPERTYKEY key, ref PropVariant pv);
        uint Commit();
    }

    [ComImport, Guid("000214F9-0000-0000-C000-000000000046"),
     InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    public interface IShellLinkW
    {
        void GetPath([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder pszFile, int cch, IntPtr pfd, uint fFlags);
        void GetIDList(out IntPtr ppidl);
        void SetIDList(IntPtr pidl);
        void GetDescription([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder pszName, int cch);
        void SetDescription([MarshalAs(UnmanagedType.LPWStr)] string pszName);
        void GetWorkingDirectory([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder pszDir, int cch);
        void SetWorkingDirectory([MarshalAs(UnmanagedType.LPWStr)] string pszDir);
        void GetArguments([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder pszArgs, int cch);
        void SetArguments([MarshalAs(UnmanagedType.LPWStr)] string pszArgs);
        void GetHotkey(out short pwHotkey);
        void SetHotkey(short wHotkey);
        void GetShowCmd(out int piShowCmd);
        void SetShowCmd(int iShowCmd);
        void GetIconLocation([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder pszIconPath, int cch, out int piIcon);
        void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)] string pszIconPath, int iIcon);
        void SetRelativePath([MarshalAs(UnmanagedType.LPWStr)] string pszPathRel, uint dwReserved);
        void Resolve(IntPtr hwnd, uint fFlags);
        void SetPath([MarshalAs(UnmanagedType.LPWStr)] string pszFile);
    }

    public static class Native
    {
        public static readonly Guid FMTID_AppUserModel = new Guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3");
        public const uint PID_ID = 5;
        public const uint PID_RelaunchCommand = 2;
        public const uint PID_RelaunchIconResource = 3;
        public const uint PID_RelaunchDisplayName = 4;

        [DllImport("shell32.dll")]
        public static extern int SHGetPropertyStoreForWindow(IntPtr hwnd, ref Guid riid, out IPropertyStore ppv);

        [DllImport("ole32.dll")]
        public static extern int PropVariantClear(ref PropVariant pvar);

        public const ushort VT_LPWSTR = 31;

        public static PROPERTYKEY Key(uint pid)
        {
            return new PROPERTYKEY { fmtid = FMTID_AppUserModel, pid = pid };
        }

        public static void SetString(IPropertyStore store, uint pid, string value)
        {
            if (string.IsNullOrEmpty(value)) return;
            var key = Key(pid);
            var pv = new PropVariant();
            pv.vt = VT_LPWSTR;
            pv.pointerValue = Marshal.StringToCoTaskMemUni(value);
            try
            {
                int hr = (int)store.SetValue(ref key, ref pv);
                if (hr != 0) throw new Exception("SetValue failed: " + hr);
            }
            finally
            {
                PropVariantClear(ref pv);
            }
        }
    }

    class Program
    {
        static int Main(string[] args)
        {
            try
            {
                if (args.Length < 1)
                {
                    Console.Error.WriteLine("Usage:");
                    Console.Error.WriteLine("  SetShellProps.exe lnk <path.lnk> <AppId> [relaunchCmd] [iconPath] [displayName]");
                    Console.Error.WriteLine("  SetShellProps.exe hwnd <hwndInt> <AppId> <relaunchCmd> <iconPath> <displayName>");
                    return 2;
                }
                string mode = args[0].ToLowerInvariant();
                if (mode == "lnk")
                {
                    return DoLnk(args);
                }
                if (mode == "hwnd")
                {
                    return DoHwnd(args);
                }
                Console.Error.WriteLine("Unknown mode: " + mode);
                return 2;
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine(ex.ToString());
                return 1;
            }
        }

        static int DoLnk(string[] args)
        {
            // lnk <path> <appId> [relaunch] [icon] [display]
            if (args.Length < 3) return 2;
            string lnkPath = Path.GetFullPath(args[1]);
            string appId = args[2];
            string relaunch = args.Length > 3 ? args[3] : null;
            string icon = args.Length > 4 ? args[4] : null;
            string display = args.Length > 5 ? args[5] : null;

            var guid = new Guid("00021401-0000-0000-C000-000000000046"); // CLSID_ShellLink
            var link = (IShellLinkW)Activator.CreateInstance(Type.GetTypeFromCLSID(guid));
            var file = (IPersistFile)link;
            // STGM_READWRITE = 2 — required to set AppUserModel properties.
            file.Load(lnkPath, 2);

            var store = (IPropertyStore)link;
            Native.SetString(store, Native.PID_ID, appId);
            if (!string.IsNullOrEmpty(relaunch))
                Native.SetString(store, Native.PID_RelaunchCommand, relaunch);
            if (!string.IsNullOrEmpty(icon))
                Native.SetString(store, Native.PID_RelaunchIconResource, icon.EndsWith(",0") ? icon : icon + ",0");
            if (!string.IsNullOrEmpty(display))
                Native.SetString(store, Native.PID_RelaunchDisplayName, display);
            store.Commit();
            file.Save(lnkPath, true);
            Console.WriteLine("OK lnk " + lnkPath);
            return 0;
        }

        static int DoHwnd(string[] args)
        {
            // hwnd <hwnd> <appId> <relaunchCmd> <iconPath> <displayName>
            if (args.Length < 6) return 2;
            long hwndVal = long.Parse(args[1]);
            IntPtr hwnd = new IntPtr(hwndVal);
            string appId = args[2];
            string relaunch = args[3];
            string icon = args[4];
            string display = args[5];

            Guid iid = typeof(IPropertyStore).GUID;
            IPropertyStore store;
            int hr = Native.SHGetPropertyStoreForWindow(hwnd, ref iid, out store);
            if (hr != 0 || store == null)
                throw new Exception("SHGetPropertyStoreForWindow failed: " + hr);

            Native.SetString(store, Native.PID_ID, appId);
            Native.SetString(store, Native.PID_RelaunchCommand, relaunch);
            Native.SetString(store, Native.PID_RelaunchIconResource, icon.EndsWith(",0") ? icon : icon + ",0");
            Native.SetString(store, Native.PID_RelaunchDisplayName, display);
            store.Commit();
            Console.WriteLine("OK hwnd " + hwndVal);
            return 0;
        }
    }
}
