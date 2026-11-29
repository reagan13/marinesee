using System;
using System.Drawing;
using System.Drawing.Drawing2D;

namespace MarineSee.Version2
{
    public static class ImageFeatures
    {
        public static double[] Extract(string path)
        {
            using (var original = Image.FromFile(path))
            {
                double scale = 128.0 / Math.Max(original.Width, original.Height);
                int width = Math.Max(3, (int)Math.Round(original.Width * scale));
                int height = Math.Max(3, (int)Math.Round(original.Height * scale));
                using (var image = new Bitmap(width, height))
                {
                    using (var graphics = Graphics.FromImage(image))
                    {
                        graphics.Clear(Color.Gray);
                        graphics.InterpolationMode = InterpolationMode.HighQualityBicubic;
                        graphics.DrawImage(original, new Rectangle(0, 0, width, height));
                    }
                    return Describe(image);
                }
            }
        }

        private static double[] Describe(Bitmap image)
        {
            const int colorLength = 48;
            const int textureLength = 256;
            const int shapeOffset = colorLength + textureLength;
            const int orientationBins = 9;
            var features = new double[shapeOffset + 16 * orientationBins];
            int width = image.Width;
            int height = image.Height;
            var gray = new double[height, width];
            for (int y = 0; y < height; y++)
            {
                for (int x = 0; x < width; x++)
                {
                    Color color = image.GetPixel(x, y);
                    features[color.R >> 4]++;
                    features[16 + (color.G >> 4)]++;
                    features[32 + (color.B >> 4)]++;
                    gray[y, x] = 0.299 * color.R + 0.587 * color.G + 0.114 * color.B;
                }
            }

            for (int y = 1; y < height - 1; y++)
            {
                for (int x = 1; x < width - 1; x++)
                {
                    int pattern = 0;
                    for (int dy = -1; dy <= 1; dy++)
                    {
                        for (int dx = -1; dx <= 1; dx++)
                        {
                            if (dx == 0 && dy == 0) continue;
                            pattern = (pattern << 1) | (gray[y + dy, x + dx] >= gray[y, x] ? 1 : 0);
                        }
                    }
                    features[colorLength + pattern]++;
                    double gx = gray[y, x + 1] - gray[y, x - 1];
                    double gy = gray[y + 1, x] - gray[y - 1, x];
                    double angle = Math.Atan2(gy, gx);
                    if (angle < 0) angle += Math.PI;
                    int bin = (int)(angle * orientationBins / Math.PI) % orientationBins;
                    int cell = 4 * (y * 4 / height) + (x * 4 / width);
                    features[shapeOffset + cell * orientationBins + bin] += Math.Sqrt(gx * gx + gy * gy);
                }
            }

            for (int i = 0; i < colorLength; i++) features[i] /= width * height;
            for (int i = colorLength; i < shapeOffset; i++) features[i] /= (width - 2) * (height - 2);
            for (int cell = 0; cell < 16; cell++)
            {
                int start = shapeOffset + cell * orientationBins;
                double squares = 1e-12;
                for (int i = start; i < start + orientationBins; i++) squares += features[i] * features[i];
                double norm = Math.Sqrt(squares);
                for (int i = start; i < start + orientationBins; i++) features[i] /= norm;
            }
            return features;
        }
    }
}
