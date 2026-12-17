//! Faehigkeitenmatrix je Zielplattform (Desktop und Android).
//!
//! Die Matrix sperrt auf Android nur die vier optionalen Desktop-Angebote:
//! Full-Upscaler, Selbstbau sowie lokale Videos und Musik-Konvertierung.
//! Die Kernservices (Installation, Packs, Katalog, Engine, Update, State)
//! bleiben plattformunabhaengig und werden hier nicht eingeschraenkt.

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Platform {
    #[default]
    Desktop,
    Android,
}

impl Platform {
    pub fn host() -> Self {
        if cfg!(target_os = "android") {
            Self::Android
        } else {
            Self::Desktop
        }
    }

    pub fn id(self) -> &'static str {
        match self {
            Self::Desktop => "desktop",
            Self::Android => "android",
        }
    }

    pub fn capabilities(self) -> Capabilities {
        match self {
            Self::Desktop => Capabilities::desktop(),
            Self::Android => Capabilities::android(),
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Capabilities {
    pub full_upscaler: bool,
    pub self_build: bool,
    pub local_videos: bool,
    pub music_conversion: bool,
}

impl Capabilities {
    pub const fn desktop() -> Self {
        Self {
            full_upscaler: true,
            self_build: true,
            local_videos: true,
            music_conversion: true,
        }
    }

    pub const fn android() -> Self {
        Self {
            full_upscaler: false,
            self_build: false,
            local_videos: false,
            music_conversion: false,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::{Capabilities, Platform};

    #[test]
    fn default_platform_is_desktop() {
        assert_eq!(Platform::default(), Platform::Desktop);
        assert_eq!(Platform::Desktop.id(), "desktop");
        assert_eq!(Platform::Android.id(), "android");
    }

    #[test]
    fn desktop_enables_all_capabilities() {
        let caps = Platform::Desktop.capabilities();
        assert!(caps.full_upscaler);
        assert!(caps.self_build);
        assert!(caps.local_videos);
        assert!(caps.music_conversion);
        assert_eq!(caps, Capabilities::desktop());
    }

    #[test]
    fn android_disables_exactly_the_four_desktop_only_capabilities() {
        let caps = Platform::Android.capabilities();
        assert!(!caps.full_upscaler);
        assert!(!caps.self_build);
        assert!(!caps.local_videos);
        assert!(!caps.music_conversion);
        let values = [
            caps.full_upscaler,
            caps.self_build,
            caps.local_videos,
            caps.music_conversion,
        ];
        assert_eq!(values.iter().filter(|value| !**value).count(), 4);
        assert_eq!(caps, Capabilities::android());
    }
}
