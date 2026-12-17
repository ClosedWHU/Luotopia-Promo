import AppKit
import CoreImage
import CoreText
import Foundation
import ImageIO
import UniformTypeIdentifiers

struct Scene: Decodable {
    let name: String
    let duration: Double
    let title: String
    let englishName: String?
    let subtitle: String
    let description: String?
    let credit: String?
    let color: String
    let intro: Bool?
    let endCard: Bool?
}

let root = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
let assets = root.appendingPathComponent("assets")
let outputRoot = root.appendingPathComponent("build/stills")
try FileManager.default.createDirectory(at: outputRoot, withIntermediateDirectories: true)

let sceneFile = URL(fileURLWithPath: CommandLine.arguments[1])
let scenes = try JSONDecoder().decode([Scene].self, from: Data(contentsOf: sceneFile))

func color(_ value: String) -> NSColor {
    var number: UInt64 = 0
    Scanner(string: value).scanHexInt64(&number)
    return NSColor(
        red: CGFloat((number >> 16) & 0xff) / 255,
        green: CGFloat((number >> 8) & 0xff) / 255,
        blue: CGFloat(number & 0xff) / 255,
        alpha: 1
    )
}

func save(_ image: NSImage, to url: URL) throws {
    guard let tiff = image.tiffRepresentation,
          let bitmap = NSBitmapImageRep(data: tiff),
          let data = bitmap.representation(using: .png, properties: [:]) else {
        throw NSError(domain: "LuotopiaPromo", code: 1)
    }
    try data.write(to: url)
}

func makePhoneChrome() throws {
    let device = NSRect(x: 0, y: 0, width: 436, height: 976)
    let screen = device.insetBy(dx: 10, dy: 10)
    let app = NSRect(x: screen.minX, y: screen.minY + 26, width: screen.width, height: 900)
    let chrome = NSImage(size: device.size)
    chrome.lockFocus()

    color("424a58").setFill()
    NSBezierPath(roundedRect: device, xRadius: 50, yRadius: 50).fill()
    color("161c26").setFill()
    NSBezierPath(roundedRect: device.insetBy(dx: 2, dy: 2), xRadius: 48, yRadius: 48).fill()

    let context = NSGraphicsContext.current!.cgContext
    context.saveGState()
    let display = NSBezierPath(roundedRect: screen, xRadius: 40, yRadius: 40)
    display.addClip()
    color("10151e").setFill()
    screen.fill()

    // The transparent opening masks the Flutter frame at the display corners.
    context.saveGState()
    context.setBlendMode(.clear)
    context.fill(app)
    context.restoreGState()

    let statusY = screen.maxY - 27
    let clock = NSAttributedString(string: "9:41", attributes: [
        .font: NSFont.monospacedDigitSystemFont(ofSize: 16, weight: .semibold),
        .foregroundColor: NSColor.white,
    ])
    clock.draw(at: NSPoint(x: screen.minX + 32, y: statusY))
    let symbols = NSImage.SymbolConfiguration(pointSize: 14, weight: .semibold)
        .applying(NSImage.SymbolConfiguration(paletteColors: [.white]))
    for (name, x) in [("cellularbars", 327), ("wifi", 350), ("battery.100", 373)] {
        if let icon = NSImage(systemSymbolName: name, accessibilityDescription: nil)?
            .withSymbolConfiguration(symbols) {
            icon.draw(at: NSPoint(x: CGFloat(x), y: statusY + 2), from: .zero, operation: .sourceOver, fraction: 1)
        }
    }
    color("05070a").setFill()
    NSBezierPath(roundedRect: NSRect(x: screen.midX - 33, y: statusY + 1, width: 66, height: 18), xRadius: 9, yRadius: 9).fill()
    NSColor.white.setFill()
    NSBezierPath(roundedRect: NSRect(x: screen.midX - 62, y: screen.minY + 9, width: 124, height: 5), xRadius: 2.5, yRadius: 2.5).fill()

    context.restoreGState()
    chrome.unlockFocus()
    try save(chrome, to: outputRoot.appendingPathComponent("phone-chrome.png"))
}

func makeIntro(_ scene: Scene) throws {
    let source = assets.appendingPathComponent("whu-library-side.jpg")
    guard let photo = NSImage(contentsOf: source) else { throw CocoaError(.fileReadCorruptFile) }
    let size = NSSize(width: 1920, height: 1080)
    let canvas = NSRect(origin: .zero, size: size)
    let photoScale = size.width / 900
    let photoRect = NSRect(x: 0, y: size.height - 600 * photoScale, width: size.width, height: 600 * photoScale)

    // Trace the foreground in the photo's 900 × 600 reference coordinates.
    let roofline: [CGPoint] = [
        .init(x: 0, y: 301), .init(x: 17, y: 284), .init(x: 58, y: 305),
        .init(x: 112, y: 308), .init(x: 115, y: 284), .init(x: 129, y: 281),
        .init(x: 132, y: 291), .init(x: 209, y: 291), .init(x: 209, y: 282),
        .init(x: 239, y: 275), .init(x: 260, y: 250), .init(x: 280, y: 227),
        .init(x: 302, y: 194), .init(x: 311, y: 167), .init(x: 314, y: 149),
        .init(x: 321, y: 138), .init(x: 328, y: 141), .init(x: 335, y: 154),
        .init(x: 340, y: 174), .init(x: 357, y: 196), .init(x: 366, y: 185),
        .init(x: 370, y: 151), .init(x: 373, y: 142), .init(x: 380, y: 148),
        .init(x: 393, y: 156), .init(x: 405, y: 159), .init(x: 420, y: 146),
        .init(x: 429, y: 147), .init(x: 435, y: 160), .init(x: 442, y: 160),
        .init(x: 443, y: 147), .init(x: 450, y: 149), .init(x: 451, y: 160),
        .init(x: 463, y: 155), .init(x: 470, y: 146), .init(x: 474, y: 134),
        .init(x: 478, y: 132), .init(x: 482, y: 143), .init(x: 482, y: 157),
        .init(x: 502, y: 175), .init(x: 534, y: 192), .init(x: 561, y: 205),
        .init(x: 574, y: 207), .init(x: 592, y: 198), .init(x: 596, y: 205),
        .init(x: 591, y: 220), .init(x: 584, y: 228), .init(x: 577, y: 247),
        .init(x: 568, y: 253), .init(x: 566, y: 262), .init(x: 604, y: 273),
        .init(x: 650, y: 297), .init(x: 678, y: 300), .init(x: 698, y: 293),
        .init(x: 707, y: 287), .init(x: 713, y: 288), .init(x: 717, y: 301),
        .init(x: 722, y: 316), .init(x: 786, y: 346), .init(x: 900, y: 346),
    ]
    let foreground = CGMutablePath()
    foreground.move(to: .zero)
    for point in roofline {
        foreground.addLine(to: CGPoint(x: point.x * photoScale, y: size.height - point.y * photoScale))
    }
    foreground.addLine(to: CGPoint(x: size.width, y: 0))
    foreground.closeSubpath()

    let font = CTFontCreateWithName("STXingkaiSC-Bold" as CFString, 328, nil)
    let fallback = CTFontCreateWithName("STKaitiSC-Bold" as CFString, 328, nil)
    let lettering = CGMutablePath()
    for (index, character) in scene.title.utf16.enumerated() {
        var code = character
        var glyph: CGGlyph = 0
        var face = font
        if !CTFontGetGlyphsForCharacters(face, &code, &glyph, 1) {
            face = fallback
            CTFontGetGlyphsForCharacters(face, &code, &glyph, 1)
        }
        guard glyph != 0, let shape = CTFontCreatePathForGlyph(face, glyph, nil) else {
            throw CocoaError(.fileReadCorruptFile)
        }
        let bounds = shape.boundingBoxOfPath
        let x = 553 + CGFloat(index) * 287
        lettering.addPath(shape, transform: CGAffineTransform(
            translationX: x - bounds.midX, y: 825 - bounds.midY
        ))
    }

    let gradedPhoto = NSImage(size: size)
    gradedPhoto.lockFocus()
    photo.draw(in: photoRect)
    let grade = NSGradient(colors: [color("142a4b").withAlphaComponent(0.34), color("182421").withAlphaComponent(0.10)])!
    grade.draw(in: canvas, angle: -90)
    gradedPhoto.unlockFocus()

    let frames = outputRoot.appendingPathComponent("intro-frames")
    try FileManager.default.createDirectory(at: frames, withIntermediateDirectories: true)
    let count = Int((scene.duration * 30).rounded())
    for frame in 0..<count {
        try autoreleasepool {
            let progress = CGFloat(frame) / CGFloat(count - 1)
            let ease = progress * progress * (3 - 2 * progress)
            let seconds = CGFloat(frame) / 30
            let reveal = min(1, max(0, (seconds - 0.48) / 0.72))
            let titleOpacity = reveal * reveal * (3 - 2 * reveal)
            let image = NSImage(size: size)
            image.lockFocus()
            let context = NSGraphicsContext.current!.cgContext
            context.translateBy(x: size.width / 2, y: size.height / 2)
            context.scaleBy(x: 1 + 0.035 * ease, y: 1 + 0.035 * ease)
            context.translateBy(x: -size.width / 2, y: -size.height / 2)
            gradedPhoto.draw(in: canvas)

            context.saveGState()
            context.setAlpha(titleOpacity)
            context.translateBy(x: 15 * ease, y: 10 * ease - 16 * (1 - titleOpacity))
            context.setShadow(offset: CGSize(width: 0, height: -3), blur: 12,
                              color: color("142a4b").withAlphaComponent(0.56).cgColor)
            context.setFillColor(color("fff4dc").cgColor)
            context.addPath(lettering)
            context.fillPath()
            context.restoreGState()

            context.addPath(foreground)
            context.clip()
            gradedPhoto.draw(in: canvas)
            image.unlockFocus()
            try save(image, to: frames.appendingPathComponent("\(frame).png"))
        }
    }
}

func drawEndCard(_ scene: Scene, titleFont: NSFont, subtitleColor: NSColor) throws {
    func asset(_ path: String) throws -> NSImage {
        let url = assets.appendingPathComponent(path)
        guard let image = NSImage(contentsOf: url) else {
            throw CocoaError(.fileReadCorruptFile, userInfo: [NSURLErrorKey: url])
        }
        return image
    }

    func label(_ text: String, font: NSFont, color: NSColor) -> NSAttributedString {
        NSAttributedString(string: text, attributes: [.font: font, .foregroundColor: color])
    }

    func drawCentered(_ text: NSAttributedString, x: CGFloat, y: CGFloat) {
        text.draw(at: NSPoint(x: x - text.size().width / 2, y: y))
    }

    let brandCenter: CGFloat = 484
    let icon = try asset("app-icon.png")
    let iconRect = NSRect(x: brandCenter - 109, y: 605, width: 218, height: 218)
    NSGraphicsContext.saveGraphicsState()
    NSBezierPath(roundedRect: iconRect, xRadius: 48, yRadius: 48).addClip()
    NSColor.white.setFill()
    iconRect.fill()
    icon.draw(in: iconRect)
    NSGraphicsContext.restoreGraphicsState()
    drawCentered(label(scene.title, font: titleFont, color: .white), x: brandCenter, y: 466)
    if let englishName = scene.englishName {
        drawCentered(
            label(englishName, font: .systemFont(ofSize: 34, weight: .semibold), color: subtitleColor),
            x: brandCenter, y: 414
        )
    }
    drawCentered(
        label(scene.subtitle, font: .systemFont(ofSize: 40, weight: .semibold), color: .white),
        x: brandCenter, y: 339
    )
    if let description = scene.description {
        drawCentered(
            label(description, font: .systemFont(ofSize: 28, weight: .regular), color: subtitleColor),
            x: brandCenter, y: 285
        )
    }
    if let credit = scene.credit {
        drawCentered(
            label(credit, font: .systemFont(ofSize: 22, weight: .medium), color: subtitleColor),
            x: 960, y: 104
        )
    }

    let groupTitle = label("珞家 QQ 用户群", font: .systemFont(ofSize: 43, weight: .semibold), color: .white)
    drawCentered(groupTitle, x: 1280, y: 849)
    let groups = [
        (file: "closedwhu_qrcode.png", caption: "一群（已满）", x: CGFloat(848), color: subtitleColor, full: true),
        (file: "rewhu_qrcode.png", caption: "扫码加入二群", x: CGFloat(1304), color: NSColor.white, full: false),
    ]
    for group in groups {
        let image = try asset("links/\(group.file)")
        let card = NSRect(x: group.x, y: 211, width: 408, height: 536)
        let height = card.width * image.size.height / image.size.width
        NSGraphicsContext.saveGraphicsState()
        NSBezierPath(roundedRect: card, xRadius: 22, yRadius: 22).addClip()
        NSColor.white.setFill()
        card.fill()
        let rect = NSRect(x: card.minX, y: card.midY - height / 2, width: card.width, height: height)
        image.draw(in: rect)
        if group.full {
            // The bottom square holds the QR code. Keep the group header sharp.
            let code = NSRect(origin: rect.origin, size: NSSize(width: rect.width, height: rect.width))
            code.clip()
            guard let data = image.tiffRepresentation, let source = CIImage(data: data) else {
                throw CocoaError(.fileReadCorruptFile)
            }
            let blurred = source.clampedToExtent()
                .applyingGaussianBlur(sigma: source.extent.width * 0.025)
                .cropped(to: source.extent)
            let overlay = NSImage(size: image.size)
            overlay.addRepresentation(NSCIImageRep(ciImage: blurred))
            overlay.draw(in: rect)
        }
        NSGraphicsContext.restoreGraphicsState()
        let caption = label(group.caption, font: .systemFont(ofSize: 33, weight: .medium), color: group.color)
        drawCentered(caption, x: card.midX, y: 770)
    }
}

func makeScene(_ scene: Scene, index: Int) throws {
    let destination = outputRoot.appendingPathComponent(String(format: "%02d-%@.png", index, scene.name))
    if scene.intro == true {
        try makeIntro(scene)
        return
    }
    let size = NSSize(width: 1920, height: 1080)
    let image = NSImage(size: size)
    image.lockFocus()
    color(scene.color).setFill()
    NSRect(origin: .zero, size: size).fill()

    let fontName = "Hiragino Sans GB"
    let titleSize: CGFloat = scene.endCard == true ? 112 : 62
    let titleFont = NSFont(name: fontName, size: titleSize) ?? .systemFont(ofSize: titleSize)
    let subtitleFont = NSFont(name: fontName, size: 34) ?? .systemFont(ofSize: 34)
    let titleColor = NSColor.white
    let subtitleColor = NSColor(calibratedRed: 0.72, green: 0.79, blue: 0.86, alpha: 1)

    if scene.endCard == true {
        try drawEndCard(scene, titleFont: titleFont, subtitleColor: subtitleColor)
    } else {
        let titleRect = NSRect(x: 110, y: 555, width: 930, height: 190)
        let paragraph = NSMutableParagraphStyle()
        paragraph.lineSpacing = 12
        let title = NSAttributedString(string: scene.title, attributes: [
            .font: titleFont,
            .foregroundColor: titleColor,
            .paragraphStyle: paragraph,
        ])
        title.draw(in: titleRect)
        let subtitle = NSAttributedString(string: scene.subtitle, attributes: [.font: subtitleFont, .foregroundColor: subtitleColor])
        subtitle.draw(at: NSPoint(x: 114, y: 485))
    }

    image.unlockFocus()
    try save(image, to: destination)
}

try makePhoneChrome()
for (index, scene) in scenes.enumerated() {
    try makeScene(scene, index: index)
}
