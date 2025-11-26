/**
 * Icon mapping for virtual output devices
 */

import {
  Gamepad2,
  Music,
  Video,
  MessageSquare,
  Mic,
  Radio,
  Headphones,
  Tv,
  Monitor,
  Speaker,
  type LucideIcon,
} from "lucide-vue-next";

export const virtualOutputIcons: Record<string, LucideIcon> = {
  gaming: Gamepad2,
  game: Gamepad2,
  games: Gamepad2,
  music: Music,
  audio: Music,
  media: Music,
  video: Video,
  movies: Video,
  stream: Video,
  chat: MessageSquare,
  voice: Mic,
  communication: MessageSquare,
  discord: MessageSquare,
  voip: Mic,
  browser: Radio,
  web: Radio,
  headphones: Headphones,
  headset: Headphones,
  tv: Tv,
  television: Tv,
  monitor: Monitor,
  display: Monitor,
  speaker: Speaker,
  speakers: Speaker,
  default: Speaker,
};

/**
 * Get icon for a virtual output based on its key/name
 */
export function getVirtualOutputIcon(key: string): LucideIcon {
  const lowerKey = key.toLowerCase();

  // Check for exact match first
  if (virtualOutputIcons[lowerKey]) {
    return virtualOutputIcons[lowerKey];
  }

  // Check if key contains any of the icon keywords
  for (const [keyword, icon] of Object.entries(virtualOutputIcons)) {
    if (lowerKey.includes(keyword)) {
      return icon;
    }
  }

  // Return default icon
  return Speaker;
}
