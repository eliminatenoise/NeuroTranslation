(module
  (import "env" "memory" (memory 1))

  ;; JavaScript supplies the same half-open, clipped scanline and f64 depth
  ;; as the stock renderer. Depth storage remains f32.
  (func $paintSpan
    (param $colourBase i32) (param $depthBase i32) (param $maskBase i32)
    (param $begin i32) (param $end i32)
    (param $z f64) (param $step f64) (param $colour i32) (param $masked i32)
    (result i32)
    (local $offset i32) (local $depthPointer i32) (local $maskedPixel i32)
    (local $written i32)
    (block $done
      (loop $pixels
        (br_if $done (i32.ge_s (local.get $begin) (local.get $end)))
        (if (local.get $masked)
          (then
            (local.set $maskedPixel
              (i32.load8_u (i32.add (local.get $maskBase) (local.get $begin))))))
        (if (i32.eqz (local.get $maskedPixel))
          (then
            (local.set $offset (i32.shl (local.get $begin) (i32.const 2)))
            (local.set $depthPointer (i32.add (local.get $depthBase) (local.get $offset)))
            (if (f64.le (local.get $z)
                    (f64.add (f64.promote_f32 (f32.load (local.get $depthPointer))) (f64.const 0.000001)))
              (then
                (f32.store (local.get $depthPointer) (f32.demote_f64 (local.get $z)))
                (i32.store (i32.add (local.get $colourBase) (local.get $offset)) (local.get $colour))
                (local.set $written (i32.add (local.get $written) (i32.const 1)))))))
        (local.set $begin (i32.add (local.get $begin) (i32.const 1)))
        (local.set $z (f64.add (local.get $z) (local.get $step)))
        (br $pixels)))
    (local.get $written))

  (func $edgeX (param $x f64) (param $y f64) (param $dx f64)
               (param $dy f64) (param $row f64) (result f64)
    (f64.add (local.get $x)
      (f64.div (f64.mul (f64.sub (local.get $row) (local.get $y)) (local.get $dx))
               (local.get $dy))))

  ;; JavaScript has already checked depth, opacity and the drawing rectangle.
  ;; Keep the scanline and depth expressions in the same order as the fallback.
  (func (export "paintOpaqueTriangle")
    (param $colourBase i32) (param $depthBase i32) (param $maskBase i32)
    (param $width i32) (param $clipLeft i32) (param $clipRight i32)
    (param $y i32) (param $stopY i32)
    (param $x0 f64) (param $x1 f64) (param $x2 f64)
    (param $y0 f64) (param $y1 f64) (param $y2 f64)
    (param $z0 f64) (param $dzdx f64) (param $dzdy f64)
    (param $colour i32) (param $masked i32)
    (result i32)
    (local $sampleY f64) (local $side0 i32) (local $side1 i32) (local $side2 i32)
    (local $left f64) (local $right f64) (local $crossing f64)
    (local $dx01 f64) (local $dy01 f64) (local $dx12 f64) (local $dy12 f64)
    (local $dx20 f64) (local $dy20 f64)
    (local $lo i32) (local $hi i32) (local $rowBase i32) (local $count i32)
    (local.set $dx01 (f64.sub (local.get $x1) (local.get $x0)))
    (local.set $dy01 (f64.sub (local.get $y1) (local.get $y0)))
    (local.set $dx12 (f64.sub (local.get $x2) (local.get $x1)))
    (local.set $dy12 (f64.sub (local.get $y2) (local.get $y1)))
    (local.set $dx20 (f64.sub (local.get $x0) (local.get $x2)))
    (local.set $dy20 (f64.sub (local.get $y0) (local.get $y2)))
    (block $finished
      (loop $rows
        (br_if $finished (i32.ge_s (local.get $y) (local.get $stopY)))
        (local.set $sampleY (f64.add (f64.convert_i32_s (local.get $y)) (f64.const 0.5)))
        (local.set $side0 (f64.gt (local.get $y0) (local.get $sampleY)))
        (local.set $side1 (f64.gt (local.get $y1) (local.get $sampleY)))
        (local.set $side2 (f64.gt (local.get $y2) (local.get $sampleY)))
        (local.set $left (f64.const inf))
        (local.set $right (f64.const -inf))
        (if (i32.ne (local.get $side0) (local.get $side1))
          (then
            (local.set $left (call $edgeX (local.get $x0) (local.get $y0)
              (local.get $dx01) (local.get $dy01) (local.get $sampleY)))
            (local.set $right (local.get $left))))
        (if (i32.ne (local.get $side1) (local.get $side2))
          (then
            (local.set $crossing (call $edgeX (local.get $x1) (local.get $y1)
              (local.get $dx12) (local.get $dy12) (local.get $sampleY)))
            (local.set $left (f64.min (local.get $left) (local.get $crossing)))
            (local.set $right (f64.max (local.get $right) (local.get $crossing)))))
        (if (i32.ne (local.get $side2) (local.get $side0))
          (then
            (local.set $crossing (call $edgeX (local.get $x2) (local.get $y2)
              (local.get $dx20) (local.get $dy20) (local.get $sampleY)))
            (local.set $left (f64.min (local.get $left) (local.get $crossing)))
            (local.set $right (f64.max (local.get $right) (local.get $crossing)))))
        ;; Clamp before converting to integers, including an entirely off-screen row.
        (local.set $lo
          (i32.trunc_f64_s (f64.min (f64.convert_i32_s (local.get $clipRight))
            (f64.max (f64.convert_i32_s (local.get $clipLeft))
              (f64.ceil (f64.sub (local.get $left) (f64.const 0.5)))))))
        (local.set $hi
          (i32.trunc_f64_s (f64.min (f64.convert_i32_s (local.get $clipRight))
            (f64.max (f64.convert_i32_s (local.get $clipLeft))
              (f64.ceil (f64.sub (local.get $right) (f64.const 0.5)))))))
        (if (i32.lt_s (local.get $lo) (local.get $hi))
          (then
            (local.set $rowBase (i32.mul (local.get $y) (local.get $width)))
            (local.set $count
              (i32.add (local.get $count)
                (call $paintSpan
                  (local.get $colourBase) (local.get $depthBase) (local.get $maskBase)
                  (i32.add (local.get $rowBase) (local.get $lo))
                  (i32.add (local.get $rowBase) (local.get $hi))
                  (f64.add
                    (f64.add (local.get $z0) (f64.mul (local.get $dzdx)
                      (f64.sub (f64.add (f64.convert_i32_s (local.get $lo)) (f64.const 0.5)) (local.get $x0))))
                    (f64.mul (f64.sub (local.get $sampleY) (local.get $y0)) (local.get $dzdy)))
                  (local.get $dzdx) (local.get $colour) (local.get $masked))))))
        (local.set $y (i32.add (local.get $y) (i32.const 1)))
        (br $rows)))
    (local.get $count))
)
