using System;
using System.Buffers.Binary;
using System.IO;

namespace Il2CppDumper
{
    internal enum MetadataHeaderKind
    {
        Standard,
        Htpx,
        Unknown
    }

    internal static class MetadataInput
    {
        private const uint StandardMagic = 0xFAB11BAF;
        private const uint HtpxMagic = 0x58505448; // ASCII HTPX read as little-endian.
        internal const string HtpxDiagnostic =
            "ERROR: HTPX container is not standard IL2CPP metadata. Supply a standard metadata export from the same authorized build with --metadata. No conversion was performed.";

        internal static (MetadataHeaderKind Kind, int? Version) ReadHeader(string path)
        {
            Span<byte> bytes = stackalloc byte[8];
            using var input = File.OpenRead(path);
            var length = 0;
            while (length < bytes.Length)
            {
                var read = input.Read(bytes.Slice(length));
                if (read == 0)
                    break;
                length += read;
            }
            if (length < 4)
                return (MetadataHeaderKind.Unknown, null);
            var magic = BinaryPrimitives.ReadUInt32LittleEndian(bytes);
            return magic switch
            {
                StandardMagic => (MetadataHeaderKind.Standard,
                    length == 8 ? BinaryPrimitives.ReadInt32LittleEndian(bytes.Slice(4)) : (int?)null),
                HtpxMagic => (MetadataHeaderKind.Htpx, null),
                _ => (MetadataHeaderKind.Unknown, null)
            };
        }

        internal static int RequireSupportedHeader(string path)
        {
            var header = ReadHeader(path);
            if (header.Kind == MetadataHeaderKind.Htpx)
                throw new NotSupportedException(HtpxDiagnostic);
            if (header.Kind != MetadataHeaderKind.Standard || header.Version is not int version)
                throw new InvalidDataException("ERROR: Standard metadata header not found or truncated.");
            if (version < 16 || version > 31)
                throw new NotSupportedException($"ERROR: Metadata header version {version} is outside the supported range 16–31.");
            return version;
        }
    }
}
