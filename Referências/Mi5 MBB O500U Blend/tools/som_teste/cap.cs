// Records the audio of ONE process tree (Windows process loopback) to a 16-bit stereo 48 kHz WAV.
// usage: cap.exe <pid> <seconds> <out.wav>
using System;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading;

[ComImport, Guid("41D949AB-9862-444A-80F6-C261334DA5EB"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IActivateAudioInterfaceCompletionHandler
{
    void ActivateCompleted(IActivateAudioInterfaceAsyncOperation op);
}

[ComImport, Guid("72A22D78-CDE4-431D-B8CC-843A71199B6D"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IActivateAudioInterfaceAsyncOperation
{
    void GetActivateResult(out int hr, [MarshalAs(UnmanagedType.IUnknown)] out object iface);
}

[ComImport, Guid("94ea2b94-e9cc-49e0-c0ff-ee64ca8f5b90"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IAgileObject
{
}

[ComImport, Guid("1CB9AD4C-DBFA-4c32-B178-C2F568A703B2"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IAudioClient
{
    [PreserveSig] int Initialize(int shareMode, uint streamFlags, long bufferDuration, long periodicity, IntPtr format, IntPtr sessionGuid);
    [PreserveSig] int GetBufferSize(out uint frames);
    [PreserveSig] int GetStreamLatency(out long latency);
    [PreserveSig] int GetCurrentPadding(out uint padding);
    [PreserveSig] int IsFormatSupported(int shareMode, IntPtr format, out IntPtr closest);
    [PreserveSig] int GetMixFormat(out IntPtr format);
    [PreserveSig] int GetDevicePeriod(out long defaultPeriod, out long minimumPeriod);
    [PreserveSig] int Start();
    [PreserveSig] int Stop();
    [PreserveSig] int Reset();
    [PreserveSig] int SetEventHandle(IntPtr handle);
    [PreserveSig] int GetService([MarshalAs(UnmanagedType.LPStruct)] Guid riid, [MarshalAs(UnmanagedType.IUnknown)] out object service);
}

[ComImport, Guid("C8ADBD64-E71E-48a0-A4DE-185C395CD317"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IAudioCaptureClient
{
    [PreserveSig] int GetBuffer(out IntPtr data, out uint frames, out uint flags, out ulong devicePosition, out ulong qpcPosition);
    [PreserveSig] int ReleaseBuffer(uint frames);
    [PreserveSig] int GetNextPacketSize(out uint frames);
}

[ComVisible(true)]
public class Handler : IActivateAudioInterfaceCompletionHandler, IAgileObject
{
    public readonly ManualResetEvent Done = new ManualResetEvent(false);
    public object Client;
    public int Hr;

    public void ActivateCompleted(IActivateAudioInterfaceAsyncOperation op)
    {
        op.GetActivateResult(out Hr, out Client);
        Done.Set();
    }
}

public static class Cap
{
    [StructLayout(LayoutKind.Sequential)]
    struct ActivationParams
    {
        public int ActivationType;      // 1 = AUDIOCLIENT_ACTIVATION_TYPE_PROCESS_LOOPBACK
        public int TargetProcessId;
        public int ProcessLoopbackMode; // 0 = include target process tree
    }

    [StructLayout(LayoutKind.Sequential)]
    struct Blob
    {
        public int Size;
        public IntPtr Data;
    }

    [StructLayout(LayoutKind.Explicit)]
    struct PropVariant
    {
        [FieldOffset(0)] public ushort Vt;
        [FieldOffset(8)] public Blob Blob;
    }

    [DllImport("Mmdevapi.dll", ExactSpelling = true, PreserveSig = false)]
    static extern void ActivateAudioInterfaceAsync([MarshalAs(UnmanagedType.LPWStr)] string path,
        [MarshalAs(UnmanagedType.LPStruct)] Guid riid, IntPtr activationParams,
        IActivateAudioInterfaceCompletionHandler handler, out IActivateAudioInterfaceAsyncOperation op);

    const int Rate = 48000, Channels = 2, Bits = 16;

    [MTAThread]
    public static int Main(string[] args)
    {
        int pid = int.Parse(args[0]);
        double seconds = double.Parse(args[1], System.Globalization.CultureInfo.InvariantCulture);
        string outPath = args[2];

        var ap = new ActivationParams { ActivationType = 1, TargetProcessId = pid, ProcessLoopbackMode = 0 };
        IntPtr apPtr = Marshal.AllocHGlobal(Marshal.SizeOf(typeof(ActivationParams)));
        Marshal.StructureToPtr(ap, apPtr, false);
        var pv = new PropVariant { Vt = 65 }; // VT_BLOB
        pv.Blob.Size = Marshal.SizeOf(typeof(ActivationParams));
        pv.Blob.Data = apPtr;
        IntPtr pvPtr = Marshal.AllocHGlobal(Marshal.SizeOf(typeof(PropVariant)));
        Marshal.StructureToPtr(pv, pvPtr, false);

        var handler = new Handler();
        IActivateAudioInterfaceAsyncOperation op;
        ActivateAudioInterfaceAsync("VAD\\Process_Loopback", typeof(IAudioClient).GUID, pvPtr, handler, out op);
        if (!handler.Done.WaitOne(5000)) { Console.Error.WriteLine("activation timeout"); return 2; }
        if (handler.Hr != 0) { Console.Error.WriteLine("activation hr 0x" + handler.Hr.ToString("X8")); return 3; }
        var client = (IAudioClient)handler.Client;

        IntPtr fmt = Marshal.AllocHGlobal(18);
        Marshal.WriteInt16(fmt, 0, 1);
        Marshal.WriteInt16(fmt, 2, Channels);
        Marshal.WriteInt32(fmt, 4, Rate);
        Marshal.WriteInt32(fmt, 8, Rate * Channels * Bits / 8);
        Marshal.WriteInt16(fmt, 12, (short)(Channels * Bits / 8));
        Marshal.WriteInt16(fmt, 14, Bits);
        Marshal.WriteInt16(fmt, 16, 0);
        uint flags = 0x00020000 | 0x00040000 | 0x80000000 | 0x08000000; // loopback, event, autoconvert, src quality
        int hr = client.Initialize(0, flags, 2000000, 0, fmt, IntPtr.Zero);
        if (hr != 0) { Console.Error.WriteLine("Initialize hr 0x" + hr.ToString("X8")); return 4; }
        var ev = new AutoResetEvent(false);
        client.SetEventHandle(ev.SafeWaitHandle.DangerousGetHandle());
        object svc;
        hr = client.GetService(typeof(IAudioCaptureClient).GUID, out svc);
        if (hr != 0) { Console.Error.WriteLine("GetService hr 0x" + hr.ToString("X8")); return 5; }
        var cap = (IAudioCaptureClient)svc;

        var data = new MemoryStream();
        var sw = Stopwatch.StartNew();
        long written = 0;
        int bpf = Channels * Bits / 8;
        client.Start();
        while (sw.Elapsed.TotalSeconds < seconds)
        {
            ev.WaitOne(100);
            uint n;
            while (cap.GetNextPacketSize(out n) == 0 && n > 0)
            {
                IntPtr p; uint frames, fl; ulong dp, qp;
                if (cap.GetBuffer(out p, out frames, out fl, out dp, out qp) != 0) break;
                var buf = new byte[frames * bpf];
                if ((fl & 2) == 0) Marshal.Copy(p, buf, 0, buf.Length); // 2 = silent
                data.Write(buf, 0, buf.Length);
                written += frames;
                cap.ReleaseBuffer(frames);
            }
            // keep the timeline when the process sends nothing (no packets while silent)
            long expected = (long)(sw.Elapsed.TotalSeconds * Rate);
            if (expected - written > Rate / 5)
            {
                long pad = expected - written - Rate / 20;
                data.Write(new byte[pad * bpf], 0, (int)(pad * bpf));
                written += pad;
            }
        }
        client.Stop();

        using (var f = new BinaryWriter(File.Create(outPath)))
        {
            int len = (int)data.Length;
            f.Write(new[] { 'R', 'I', 'F', 'F' }); f.Write(36 + len);
            f.Write(new[] { 'W', 'A', 'V', 'E', 'f', 'm', 't', ' ' }); f.Write(16);
            f.Write((short)1); f.Write((short)Channels); f.Write(Rate); f.Write(Rate * bpf);
            f.Write((short)bpf); f.Write((short)Bits);
            f.Write(new[] { 'd', 'a', 't', 'a' }); f.Write(len);
            data.WriteTo(f.BaseStream);
        }
        Console.WriteLine("ok " + written + " frames");
        return 0;
    }
}
