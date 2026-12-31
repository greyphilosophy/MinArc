#pragma once

// JX01 wire IDs. Only the reader may interpret a raster 17 as a patch.
namespace jx {
constexpr unsigned gradient = 17, firstImage = 18, lastImage = 40, patch = 41;
constexpr unsigned geometry = 64, dynamics = 65;
static_assert(gradient < firstImage && firstImage <= lastImage && lastImage < patch &&
              patch < geometry && geometry < dynamics && dynamics < 256);

constexpr bool raster(unsigned n, unsigned width){
    return width >= 8 && width <= 1024 && n && n % width == 0;
}

// Resolve the old alias before dispatch. Invalid spans are rejected by
// the plan parser. A numeric group (width one) admits neither meaning.
constexpr unsigned canonical(unsigned mode, unsigned width){
    return mode == gradient && width >= 8 ? patch : mode;
}
constexpr bool wholeImage(unsigned mode){
    return firstImage <= mode && mode <= lastImage;
}
}
