# ASCII Christmas Tree 🎄

**İzle:** https://nidakd.github.io/ascii-christmas-tree/

Sayfadaki animasyon tarayıcıda canlı çalışır (`index.html`, JavaScript). `yilbasi_agaci.py` aynı animasyonu video dosyası olarak üretir.

Python ile ASCII karakterlerden oluşan, dikey (1080x1920) yılbaşı ağacı animasyonu.

- Ağaç, etrafında dönen bir ışıkla yukarıdan aşağıya oluşur
- Altın ve kırmızı şeritler, süs topları, hediye paketleri ve kar
- Üst tarafta yavaşça uçan isimler
- Kapanışta "MERRY CHRISTMAS"

## Kurulum

Python 3, [ffmpeg](https://ffmpeg.org) ve iki kütüphane gerekir:

```bash
pip install numpy pillow
```

## Kullanım

```bash
python3 yilbasi_agaci.py
```

Çıktı `yilbasi_agaci.mp4` olur. Tek bir kare denemek için:

```bash
python3 yilbasi_agaci.py --kare 13
```

## Ayarlar

`yilbasi_agaci.py` içinde `IMZA`, `YAZI`, `YIL`, `SURE` ve `ISIMLER` değerlerini değiştirebilirsin.

Yazı tipi olarak macOS'taki Menlo kullanılır; başka sistemlerde görünüm farklı olabilir.

## İlham

Görsel fikir [kinet.dev'in bu paylaşımından](https://www.instagram.com/p/DhQSlh1K5HH/) alınmıştır. Kod sıfırdan yazılmıştır.
