// アプリのアイコンを描く   swift icon.swift <出力png> [full]
import Cocoa
let r = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: 1024, pixelsHigh: 1024, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: r)
func c(_ h: Int) -> NSColor { NSColor(red: CGFloat(h >> 16 & 255) / 255, green: CGFloat(h >> 8 & 255) / 255, blue: CGFloat(h & 255) / 255, alpha: 1) }
let full = CommandLine.arguments.count > 2   // 余白と角丸のない版（スマホ用）
if full { let t = NSAffineTransform(); t.scale(by: 1024.0 / 824); t.translateX(by: -100, yBy: -100); t.concat() }
let box = full ? NSBezierPath(rect: NSRect(x: 100, y: 100, width: 824, height: 824)) : NSBezierPath(roundedRect: NSRect(x: 100, y: 100, width: 824, height: 824), xRadius: 185, yRadius: 185)
NSGradient(starting: c(0x4FA3D9), ending: c(0xBFE3F5))!.draw(in: box, angle: -90); box.addClip()
func line(_ p: [(Double, Double)], _ h: Int, _ w: CGFloat = 40) { let b = NSBezierPath(); b.move(to: NSPoint(x: p[0].0, y: p[0].1)); for i in stride(from: 1, to: p.count, by: 3) { b.curve(to: NSPoint(x: p[i+2].0, y: p[i+2].1), controlPoint1: NSPoint(x: p[i].0, y: p[i].1), controlPoint2: NSPoint(x: p[i+1].0, y: p[i+1].1)) }; b.lineWidth = w; b.lineCapStyle = .round; c(h).setStroke(); b.stroke() }
func shape(_ p: [(Double, Double)], _ h: Int) { let b = NSBezierPath(); b.move(to: NSPoint(x: p[0].0, y: p[0].1)); for q in p.dropFirst() { b.line(to: NSPoint(x: q.0, y: q.1)) }; b.close(); b.lineJoinStyle = .round; b.lineWidth = 24; c(h).setFill(); c(h).setStroke(); b.fill(); b.stroke() }
shape([(-20, 430), (330, 640), (512, 810), (560, 810), (740, 640), (1090, 430)], 0x4A6FA5)          // 富士山
shape([(405, 712), (512, 810), (560, 810), (667, 712), (610, 736), (566, 690), (520, 738), (470, 694)], 0xF7FBFF)
let hill = NSBezierPath(rect: NSRect(x: 60, y: 60, width: 920, height: 330)); c(0x2F7A4B).setFill(); hill.fill()
let rail = NSBezierPath(rect: NSRect(x: 60, y: 176, width: 920, height: 26)); c(0x16382A).setFill(); rail.fill()
func body(_ h: Int) -> NSBezierPath { let b = NSBezierPath(); b.move(to: NSPoint(x: 60, y: 216)); b.line(to: NSPoint(x: 800, y: 216)); b.curve(to: NSPoint(x: 840, y: 262), controlPoint1: NSPoint(x: 850, y: 216), controlPoint2: NSPoint(x: 862, y: 244)); b.curve(to: NSPoint(x: 520, y: 470), controlPoint1: NSPoint(x: 740, y: 330), controlPoint2: NSPoint(x: 650, y: 462)); b.line(to: NSPoint(x: 60, y: 476)); b.close(); c(h).setFill(); return b }
let train = body(0xFFFFFF); train.fill()                                                     // 流線形の列車
NSGraphicsContext.saveGraphicsState(); train.addClip()
let band = NSBezierPath(rect: NSRect(x: 60, y: 268, width: 900, height: 38)); c(0x2B6BE4).setFill(); band.fill(); NSGraphicsContext.restoreGraphicsState()
shape([(560, 402), (612, 372), (660, 372), (606, 420), (562, 432)], 0x10192B)                 // 運転台の窓
for x in [130.0, 235.0, 340.0, 445.0] { let w = NSBezierPath(roundedRect: NSRect(x: x, y: 356, width: 66, height: 56), xRadius: 14, yRadius: 14); c(0x10192B).setFill(); w.fill() }
try! r.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: CommandLine.arguments[1]))
