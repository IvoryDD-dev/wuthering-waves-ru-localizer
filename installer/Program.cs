// WuWa RU Localizer — open-source installer (C# / .NET Framework 4.x, no external dependencies)
// Source of truth: manifest.json (in the repo / next to this exe).
// It reads the manifest, picks the pak for the installed game version, downloads it
// from GitHub Releases, verifies SHA-256 and installs it as the overlay pak.
// It also installs our own pak signature-check bypass (winmm.dll + wuwa_ru_sig.dll)
// into Client\Binaries\Win64 when the manifest entry has a "loader" section.
//
// Build:   installer\build.ps1   (uses csc.exe from .NET Framework 4.x)
// Usage:   WuWa_RU_installer.exe [--uninstall] [--paks-dir PATH] [--version X.Y.Z] [--no-pause]

using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Net;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;

namespace WuWaRuInstaller
{
    internal static class Program
    {
        private const string Repo = "IvoryDD-dev/wuthering-waves-ru-localizer";
        private const string RawManifest = "https://raw.githubusercontent.com/" + Repo + "/main/manifest.json";
        private const string ActivePakName = "pakchunk0-WindowsNoEditor_10000_P.pak";

        private static int Main(string[] args)
        {
            try { ServicePointManager.SecurityProtocol |= (SecurityProtocolType)3072; } catch { } // TLS 1.2
            bool uninstall = false, noPause = false;
            string paksDirArg = null, versionArg = null, manifestArg = null;

            for (int i = 0; i < args.Length; i++)
            {
                switch (args[i])
                {
                    case "--uninstall": uninstall = true; break;
                    case "--no-pause": noPause = true; break;
                    case "--paks-dir": paksDirArg = Next(args, ref i); break;
                    case "--version": versionArg = Next(args, ref i); break;
                    case "--manifest": manifestArg = Next(args, ref i); break;
                    default:
                        Console.WriteLine("Unknown argument: " + args[i]);
                        return 2;
                }
            }

            try
            {
                return Run(uninstall, noPause, paksDirArg, versionArg, manifestArg);
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine("ERROR: " + ex.Message);
                return 1;
            }
        }

        private static string Next(string[] a, ref int i)
        {
            if (i + 1 >= a.Length) throw new ArgumentException("Missing value for " + a[i]);
            i++;
            return a[i];
        }

        private static int Run(bool uninstall, bool noPause, string paksDirArg, string versionArg, string manifestArg)
        {
            string paksDir = FindGamePaks(paksDirArg);
            if (paksDir == null) throw new Exception("Game Paks directory not found. Use --paks-dir \"...\\Client\\Content\\Paks\"");
            Console.WriteLine("Game Paks: " + paksDir);

            foreach (var p in System.Diagnostics.Process.GetProcesses())
            {
                try
                {
                    if (Regex.IsMatch(p.ProcessName, "Wuthering|Client-Win64"))
                        throw new Exception("Game is running. Close the game first.");
                }
                catch (InvalidOperationException) { /* process exited */ }
            }

            if (uninstall)
            {
                return UninstallAll(paksDir);
            }

            // ---- manifest -----------------------------------------------------
            string json = LoadManifest(manifestArg);
            var manifest = (Dictionary<string, object>)new Json().Parse(json);
            var versions = (Dictionary<string, object>)manifest["versions"];
            string gameVersion = versionArg ?? DetectGameVersion(paksDir);
            if (string.IsNullOrEmpty(gameVersion)) throw new Exception("Could not detect game version. Pass --version X.Y.Z");

            if (!versions.ContainsKey(gameVersion))
            {
                Console.Error.WriteLine("No pak in manifest for game version " + gameVersion + ".");
                Console.Error.WriteLine("Known versions: " + string.Join(", ", versions.Keys));
                Console.Error.WriteLine("Install a specific pak anyway: WuWa_RU_installer.exe --version <known>");
                return 3;
            }
            string useVersion = gameVersion;

            var entry = (Dictionary<string, object>)versions[useVersion];
            string pakName = (string)entry["pak"];
            string sha = entry.ContainsKey("pak_sha256") ? ((string)entry["pak_sha256"]).ToLowerInvariant() : null;
            string url = ((string)entry["release_url"]).TrimEnd('/') + "/" + pakName;
            string active = Path.Combine(paksDir, ActivePakName);
            Console.WriteLine("Game version: " + gameVersion + " -> pak " + useVersion + " (" + pakName + ")");

            string temp = Path.Combine(Path.GetTempPath(), "wuwa_ru_" + pakName);
            if (File.Exists(temp) && sha != null && Sha256(temp) != sha)
            {
                File.Delete(temp);
            }
            if (!File.Exists(temp))
            {
                Console.WriteLine("Downloading: " + url);
                using (var wc = new WebClient())
                {
                    wc.Headers.Add("User-Agent", "WuWaRUinstaller/" + Assembly.GetExecutingAssembly().GetName().Version);
                    wc.DownloadFile(url, temp);
                }
            }
            else
            {
                Console.WriteLine("Using cached pak: " + temp);
            }

            if (sha != null)
            {
                string have = Sha256(temp);
                if (have != sha) throw new Exception("SHA-256 mismatch: " + have + " != " + sha);
                Console.WriteLine("SHA-256 OK: " + have);
            }

            // ---- install: move old mod paks aside, copy the new pak -------------
            var patterns = new[] { "pakchunk0-WindowsNoEditor_*_P.pak", "WuWa_RU*.pak", "Russian_*.pak" };
            var old = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (var pat in patterns)
                foreach (var f in Directory.GetFiles(paksDir, pat))
                    if (!string.Equals(Path.GetFileName(f), ActivePakName, StringComparison.OrdinalIgnoreCase))
                        old.Add(f);
            if (File.Exists(active)) old.Add(active);

            foreach (var f in old)
            {
                string bak = MoveAside(f);
                Console.WriteLine("previous mod moved aside: " + bak);
            }

            File.Copy(temp, active, true);
            string h1 = Sha256(temp), h2 = Sha256(active);
            if (h1 != h2) throw new Exception("Hash mismatch after copy: " + h1 + " vs " + h2);
            Console.WriteLine("OK installed: " + active);
            Console.WriteLine("sha256: " + h2);

            // ---- install loader (pak signature-check bypass) -----------------
            if (entry.ContainsKey("loader") && entry["loader"] is Dictionary<string, object>)
            {
                InstallLoader((Dictionary<string, object>)entry["loader"], (string)entry["release_url"], paksDir);
            }
            Console.WriteLine("Launch the game to play in Russian. Uninstall: WuWa_RU_installer.exe --uninstall");
            return 0;
        }

        private static string Win64Dir(string paksDir)
        {
            return Path.GetFullPath(Path.Combine(paksDir, "..", "..", "Binaries", "Win64"));
        }

        private static void InstallLoader(Dictionary<string, object> loader, string releaseUrl, string paksDir)
        {
            string win64 = Win64Dir(paksDir);
            if (!Directory.Exists(win64)) throw new Exception("Game Win64 directory not found: " + win64);
            string baseUrl = releaseUrl.TrimEnd('/');
            string selfDir = Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location) ?? "";
            foreach (string key in new[] { "winmm", "sig" })
            {
                if (!loader.ContainsKey(key) || !(loader[key] is Dictionary<string, object>)) continue;
                var spec = (Dictionary<string, object>)loader[key];
                string asset = (string)spec["asset"];
                string sha = spec.ContainsKey("sha256") ? ((string)spec["sha256"]).ToLowerInvariant() : null;

                string src = Path.Combine(selfDir, asset);
                if (!File.Exists(src) || (sha != null && Sha256(src) != sha))
                {
                    string cache = Path.Combine(Path.GetTempPath(), "wuwa_ru_" + asset);
                    if (File.Exists(cache) && sha != null && Sha256(cache) != sha) File.Delete(cache);
                    if (!File.Exists(cache))
                    {
                        string url = baseUrl + "/" + asset;
                        Console.WriteLine("Downloading loader: " + url);
                        using (var wc = new WebClient())
                        {
                            wc.Headers.Add("User-Agent", "WuWaRUinstaller/" + Assembly.GetExecutingAssembly().GetName().Version);
                            wc.DownloadFile(url, cache);
                        }
                    }
                    src = cache;
                }
                if (sha != null)
                {
                    string have = Sha256(src);
                    if (have != sha) throw new Exception("SHA-256 mismatch for loader " + asset + ": " + have + " != " + sha);
                }

                string target = Path.Combine(win64, asset);
                if (File.Exists(target) && (sha == null || Sha256(target) != sha))
                {
                    string bak = MoveAside(target);
                    Console.WriteLine("existing " + asset + " moved aside: " + bak);
                }
                File.Copy(src, target, true);
                string t1 = Sha256(src), t2 = Sha256(target);
                if (t1 != t2) throw new Exception("Hash mismatch after copying " + asset + ": " + t1 + " vs " + t2);
                Console.WriteLine("OK installed loader: " + target);
                Console.WriteLine("sha256: " + t2);
            }
            Console.WriteLine("Pak signature-check bypass installed (winmm.dll + wuwa_ru_sig.dll).");
        }

        private static int UninstallAll(string paksDir)
        {
            bool removed = false;
            string active = Path.Combine(paksDir, ActivePakName);
            if (File.Exists(active))
            {
                string bak = MoveAside(active);
                Console.WriteLine("Uninstalled pak (moved aside): " + bak);
                removed = true;
            }
            else
            {
                Console.WriteLine("No active pak to uninstall: " + ActivePakName + " not found.");
            }

            string win64 = Win64Dir(paksDir);
            string sig = Path.Combine(win64, "wuwa_ru_sig.dll");
            string winmm = Path.Combine(win64, "winmm.dll");
            if (File.Exists(sig))
            {
                if (File.Exists(winmm))
                {
                    string bak = MoveAside(winmm);
                    Console.WriteLine("Uninstalled loader (moved aside): " + bak);
                    removed = true;
                }
                string sigBak = MoveAside(sig);
                Console.WriteLine("Uninstalled loader (moved aside): " + sigBak);
                removed = true;
            }
            else
            {
                Console.WriteLine("No loader files to uninstall.");
            }

            if (!removed)
            {
                Console.WriteLine("Nothing to uninstall.");
                return 0;
            }
            Console.WriteLine("Game will use original English text now.");
            return 0;
        }

        private static string MoveAside(string path)
        {
            string stamp = DateTime.Now.ToString("yyyyMMdd-HHmmss", CultureInfo.InvariantCulture);
            string bak = path + ".disabled";
            if (File.Exists(bak)) bak = path + "." + stamp + ".disabled";
            File.Move(path, bak);
            return bak;
        }

        private static string FindGamePaks(string given)
        {
            var cands = new List<string>();
            if (!string.IsNullOrWhiteSpace(given)) cands.Add(given);
            string env = Environment.GetEnvironmentVariable("WUWA_PAKS_DIR");
            if (!string.IsNullOrWhiteSpace(env)) cands.Add(env);
            string[] drives = { "C:", "D:", "E:" };
            foreach (var d in drives)
            {
                cands.Add(d + "\\Program Files\\Wuthering Waves\\Wuthering Waves Game\\Client\\Content\\Paks");
                cands.Add(d + "\\Program Files (x86)\\Steam\\steamapps\\common\\Wuthering Waves\\Wuthering Waves Game\\Client\\Content\\Paks");
                cands.Add(d + "\\SteamLibrary\\steamapps\\common\\Wuthering Waves\\Wuthering Waves Game\\Client\\Content\\Paks");
            }
            foreach (var c in cands)
                if (File.Exists(Path.Combine(c, "pakchunk0-WindowsNoEditor.pak"))) return c;
            return null;
        }

        private static string DetectGameVersion(string paksDir)
        {
            // ...\Wuthering Waves Game\Client\Content\Paks -> ...\Wuthering Waves Game
            string gameRoot = Path.GetFullPath(Path.Combine(paksDir, "..", "..", ".."));
            string res = Path.Combine(gameRoot, "Client", "Saved", "Resources");
            Version best = null; string bestName = null;
            if (Directory.Exists(res))
            {
                foreach (var d in Directory.GetDirectories(res))
                {
                    string n = Path.GetFileName(d);
                    if (!Regex.IsMatch(n, @"^\d+\.\d+\.\d+$")) continue;
                    Version v;
                    if (Version.TryParse(n, out v) && (best == null || v > best)) { best = v; bestName = n; }
                }
            }
            if (bestName != null) return bestName;

            string cfg = Path.Combine(gameRoot, "launcherDownloadConfig.json");
            if (File.Exists(cfg))
            {
                var m = Regex.Matches(File.ReadAllText(cfg), "\"version\"\\s*:\\s*\"(\\d+\\.\\d+\\.\\d+)\"");
                foreach (Match x in m)
                {
                    Version v;
                    if (Version.TryParse(x.Groups[1].Value, out v) && (best == null || v > best)) { best = v; bestName = x.Groups[1].Value; }
                }
                if (bestName != null) return bestName;
            }
            return null;
        }

        private static string LoadManifest(string explicitPath)
        {
            if (!string.IsNullOrEmpty(explicitPath))
            {
                if (!File.Exists(explicitPath)) throw new Exception("Manifest not found: " + explicitPath);
                return File.ReadAllText(explicitPath, Encoding.UTF8);
            }
            string local = Path.Combine(Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location), "manifest.json");
            if (File.Exists(local)) return File.ReadAllText(local, Encoding.UTF8);

            Console.WriteLine("Downloading manifest...");
            using (var wc = new WebClient())
            {
                wc.Headers.Add("User-Agent", "WuWaRUinstaller");
                return wc.DownloadString(RawManifest);
            }
        }

        private static string Sha256(string path)
        {
            using (var sha = SHA256.Create())
            using (var fs = File.OpenRead(path))
            {
                var hash = sha.ComputeHash(fs);
                var sb = new StringBuilder(hash.Length * 2);
                foreach (var b in hash) sb.Append(b.ToString("x2"));
                return sb.ToString();
            }
        }
    }

    // Minimal JSON parser (objects, arrays, strings, numbers, bool, null) — no dependencies.
    internal sealed class Json
    {
        private string s; private int i;
        public object Parse(string text) { s = text; i = 0; var v = Value(); Ws(); return v; }
        private void Ws() { while (i < s.Length && char.IsWhiteSpace(s[i])) i++; }
        private char Peek() { Ws(); if (i >= s.Length) throw new Exception("JSON: unexpected end"); return s[i]; }
        private object Value()
        {
            char c = Peek();
            if (c == '{') return Obj();
            if (c == '[') return Arr();
            if (c == '"') return Str();
            if (c == 't') { Expect("true"); return true; }
            if (c == 'f') { Expect("false"); return false; }
            if (c == 'n') { Expect("null"); return null; }
            return Num();
        }
        private void Expect(string w) { if (i + w.Length > s.Length || s.Substring(i, w.Length) != w) throw new Exception("JSON: expected " + w); i += w.Length; }
        private Dictionary<string, object> Obj()
        {
            var d = new Dictionary<string, object>(); i++;
            if (Peek() == '}') { i++; return d; }
            while (true)
            {
                Ws(); if (s[i] != '"') throw new Exception("JSON: expected key"); string k = Str();
                Ws(); if (s[i] != ':') throw new Exception("JSON: expected ':'"); i++;
                d[k] = Value(); Ws();
                if (s[i] == ',') { i++; continue; }
                if (s[i] == '}') { i++; return d; }
                throw new Exception("JSON: expected ',' or '}'");
            }
        }
        private List<object> Arr()
        {
            var l = new List<object>(); i++;
            if (Peek() == ']') { i++; return l; }
            while (true)
            {
                l.Add(Value()); Ws();
                if (s[i] == ',') { i++; continue; }
                if (s[i] == ']') { i++; return l; }
                throw new Exception("JSON: expected ',' or ']'");
            }
        }
        private string Str()
        {
            var sb = new StringBuilder(); i++;
            while (i < s.Length)
            {
                char c = s[i++];
                if (c == '"') return sb.ToString();
                if (c == '\\' && i < s.Length)
                {
                    char e = s[i++];
                    switch (e)
                    {
                        case 'n': sb.Append('\n'); break;
                        case 't': sb.Append('\t'); break;
                        case 'r': sb.Append('\r'); break;
                        case '"': sb.Append('"'); break;
                        case '\\': sb.Append('\\'); break;
                        case '/': sb.Append('/'); break;
                        case 'u':
                            sb.Append((char)Convert.ToInt32(s.Substring(i, 4), 16)); i += 4; break;
                        default: sb.Append(e); break;
                    }
                }
                else sb.Append(c);
            }
            throw new Exception("JSON: unterminated string");
        }
        private object Num()
        {
            int st = i;
            while (i < s.Length && (char.IsDigit(s[i]) || s[i] == '-' || s[i] == '+' || s[i] == '.' || s[i] == 'e' || s[i] == 'E')) i++;
            if (st == i) throw new Exception("JSON: unexpected char");
            return double.Parse(s.Substring(st, i - st), CultureInfo.InvariantCulture);
        }
    }
}
