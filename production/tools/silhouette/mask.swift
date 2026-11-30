// The person's mask with Apple Vision (Neural Engine). Usage: mask <input_dir> <output_dir> <from> <to> [person|subject]
import Foundation
import Vision
import CoreImage
import ImageIO
import UniformTypeIdentifiers

let a = CommandLine.arguments
let input = URL(fileURLWithPath: a[1]), output = URL(fileURLWithPath: a[2])
let start = Int(a[3])!, end = Int(a[4])!
let mode = a.count > 5 ? a[5] : "person"
try? FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)
let ctx = CIContext()
let t0 = Date()
for i in start...end {
    let name = String(format: "%04d.png", i)
    let url = input.appendingPathComponent(name)
    guard let src = CGImageSourceCreateWithURL(url as CFURL, nil), let img = CGImageSourceCreateImageAtIndex(src, 0, nil) else { continue }
    let h = VNImageRequestHandler(cgImage: img, options: [:])
    var mask: CIImage?
    if mode == "subject" {
        let r = VNGenerateForegroundInstanceMaskRequest()
        try h.perform([r])
        if let o = r.results?.first {
            let pb = try o.generateScaledMaskForImage(forInstances: o.allInstances, from: h)
            mask = CIImage(cvPixelBuffer: pb)
        }
    } else {
        let r = VNGeneratePersonSegmentationRequest()
        r.qualityLevel = .accurate
        r.outputPixelFormat = kCVPixelFormatType_OneComponent8
        try h.perform([r])
        if let pb = r.results?.first?.pixelBuffer {
            var m = CIImage(cvPixelBuffer: pb)
            m = m.transformed(by: CGAffineTransform(scaleX: CGFloat(img.width) / m.extent.width, y: CGFloat(img.height) / m.extent.height))
            mask = m
        }
    }
    guard let m = mask, let cg = ctx.createCGImage(m, from: CGRect(x: 0, y: 0, width: img.width, height: img.height), format: .L8, colorSpace: CGColorSpaceCreateDeviceGray()) else { continue }
    let d = CGImageDestinationCreateWithURL(output.appendingPathComponent(name) as CFURL, UTType.png.identifier as CFString, 1, nil)!
    CGImageDestinationAddImage(d, cg, nil)
    CGImageDestinationFinalize(d)
}
print("done", end - start + 1, "frames in", String(format: "%.1f", Date().timeIntervalSince(t0)), "s")
