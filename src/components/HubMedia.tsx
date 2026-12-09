"use client";

import { useState } from "react";

/** Product gallery + YouTube facade for hub products (no script until ▶ is pressed). */
export default function HubMedia({
  images,
  alt,
  video,
  playLabel,
}: {
  images: { src: string; card: string }[];
  alt: string;
  video?: { id: string; start?: number } | null;
  playLabel?: string;
}) {
  const [idx, setIdx] = useState(0);
  const [playing, setPlaying] = useState(false);
  const list = images && images.length ? images : [{ src: "", card: "" }];
  const current = list[Math.min(idx, list.length - 1)];

  return (
    <div className="aef aef-detail">
      <div className="aef-top">
        <span className="aef-site">www.boppfilmsale.com</span>
        <span className="aef-brand">
          AEC GROUP<span>安徽东渐</span>
        </span>
        <span className="aef-mail">sale@boppfilmsale.com</span>
      </div>
      <div className="aef-stage">
        {current.src ? (
          <img className="hub-big" src={current.src} alt={alt} width={900} height={700} decoding="async" />
        ) : (
          <div className="noimg">AEC GROUP</div>
        )}
        {list.length > 1 && (
          <div className="hub-thumbs">
            {list.map((image, i) => (
              <button
                key={image.src + i}
                type="button"
                className={i === idx ? "active" : ""}
                onClick={() => setIdx(i)}
                aria-label={`${alt} ${i + 1}`}
                aria-current={i === idx}
              >
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={image.card || image.src} alt="" loading="lazy" />
              </button>
            ))}
          </div>
        )}
      </div>
      <div className="aef-foot">
        <span>No.1158 Huizhou Ave., Baohe Dist., Hefei, Anhui, China</span>
        <span>Tel / WhatsApp 18919659471</span>
      </div>
      {video && video.id ? (
        playing ? (
          <iframe
            className="hub-yt-frame"
            src={`https://www.youtube-nocookie.com/embed/${encodeURIComponent(video.id)}?autoplay=1&rel=0&start=${Number(video.start || 0)}`}
            title={playLabel || "Product video"}
            allow="accelerometer; autoplay; encrypted-media; picture-in-picture"
            allowFullScreen
          />
        ) : (
          <button type="button" className="hub-yt" onClick={() => setPlaying(true)} aria-label={playLabel || "Play product video"}>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={`https://i.ytimg.com/vi/${video.id}/hqdefault.jpg`} alt="" loading="lazy" decoding="async" />
            <span className="hub-yt-play" aria-hidden="true">▶</span>
            {playLabel ? <span className="hub-yt-cap">{playLabel}</span> : null}
          </button>
        )
      ) : null}
    </div>
  );
}
