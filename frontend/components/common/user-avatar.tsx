"use client";

import Image from "next/image";
import { assetUrl } from "@/lib/assets";

type AvatarSize = "sm" | "md" | "lg";

const SIZE_CONFIG: Record<AvatarSize, { px: number; circleClass: string; textClass: string }> = {
  sm: { px: 32, circleClass: "size-8", textClass: "text-xs font-bold" },
  md: { px: 36, circleClass: "size-9", textClass: "text-xs font-semibold" },
  lg: { px: 64, circleClass: "size-16", textClass: "text-xl font-semibold" },
};

/** Return a single uppercase fallback initial from the user's name or email. */
export function getUserInitial(fullName?: string | null, email?: string | null): string {
  const source = fullName?.trim() || email?.trim() || "?";
  return source.charAt(0).toUpperCase();
}

type UserAvatarProps = {
  fullName?: string | null;
  email?: string | null;
  avatarUrl?: string | null;
  size?: AvatarSize;
  alt?: string;
};

/** Circular user avatar showing an uploaded photo or a centered initial letter. */
export function UserAvatar({
  fullName,
  email,
  avatarUrl,
  size = "md",
  alt,
}: UserAvatarProps) {
  const { px, circleClass, textClass } = SIZE_CONFIG[size];
  const resolvedAvatar = assetUrl(avatarUrl);
  const label = alt ?? (fullName?.trim() || email?.trim() || "User avatar");

  return (
    <span className="avatar avatar-placeholder shrink-0">
      {resolvedAvatar ? (
        <Image
          unoptimized
          src={resolvedAvatar}
          alt={label}
          width={px}
          height={px}
          className={`${circleClass} rounded-full object-cover`}
        />
      ) : (
        <span
          aria-label={label}
          className={`flex ${circleClass} items-center justify-center rounded-full bg-primary/10 leading-none text-primary select-none ${textClass}`}
        >
          {getUserInitial(fullName, email)}
        </span>
      )}
    </span>
  );
}
