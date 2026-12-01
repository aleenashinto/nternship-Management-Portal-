import React, { useState } from 'react';
import { useTheme } from '../context/ThemeContext';

/**
 * Single swappable Logo component (Phase 0 SYS-04 / SiteSetting(logo)).
 * Dynamically resolves primary_logo, dark_logo, light_logo, or mobile_logo
 * from ThemeContext / SiteSetting and gracefully falls back to /beat-logo.png.
 */
const Logo = ({
  variant = 'auto', // 'auto' | 'primary' | 'dark' | 'light' | 'mobile'
  size = 'md',      // 'sm' | 'md' | 'lg'
  showTitle = false,
  subtitle = '',
  className = '',
  imgClassName = '',
}) => {
  const { branding, theme } = useTheme() || {};
  const [hasError, setHasError] = useState(false);

  const isDarkSurface =
    variant === 'dark' ||
    (variant === 'auto' &&
      (theme?.color_mode === 'dark' ||
        (theme?.header_color &&
          theme.header_color.toLowerCase() !== '#ffffff' &&
          theme.header_color.toLowerCase() !== '#f8fafc')));

  const resolveLogoSrc = () => {
    if (hasError) return '/beat-logo.png';
    if (variant === 'mobile') {
      return branding?.mobile_logo || branding?.primary_logo || '/beat-logo.png';
    }
    if (variant === 'dark' || isDarkSurface) {
      return branding?.dark_logo || branding?.primary_logo || '/beat-logo.png';
    }
    if (variant === 'light') {
      return branding?.light_logo || branding?.primary_logo || '/beat-logo.png';
    }
    return branding?.primary_logo || branding?.logo || '/beat-logo.png';
  };

  const dimensions =
    size === 'sm'
      ? { className: 'h-7 w-auto', width: 84, height: 28 }
      : size === 'lg'
      ? { className: 'h-10 w-auto', width: 120, height: 40 }
      : { className: 'h-9 w-auto', width: 108, height: 36 };

  const siteName = branding?.site_name || 'Beat Internship Portal';

  return (
    <div className={`inline-flex items-center space-x-2.5 ${className}`} data-testid="site-logo">
      <img
        src={resolveLogoSrc()}
        alt={siteName}
        width={dimensions.width}
        height={dimensions.height}
        onError={() => setHasError(true)}
        className={`${dimensions.className} object-contain shrink-0 ${imgClassName}`}
      />
      {showTitle && (
        <div className="min-w-0">
          <span className="font-bold text-slate-900 text-sm block truncate leading-tight">
            {siteName}
          </span>
          {subtitle && (
            <span className="text-[11px] font-semibold text-slate-600 uppercase tracking-wider block">
              {subtitle}
            </span>
          )}
        </div>
      )}
    </div>
  );
};

export default Logo;
