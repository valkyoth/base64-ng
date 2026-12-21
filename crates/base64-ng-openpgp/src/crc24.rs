pub(crate) const CRC24_INIT: u32 = 0xB7_04_CE;
const CRC24_POLY: u32 = 0x86_4C_FB;

pub(crate) fn crc24(bytes: &[u8]) -> u32 {
    let mut crc = CRC24_INIT;
    for byte in bytes {
        crc ^= u32::from(*byte) << 16;
        for _ in 0..8 {
            crc <<= 1;
            crc ^= CRC24_POLY & 0u32.wrapping_sub((crc >> 24) & 1);
        }
    }
    crc & 0x00_FF_FF_FF
}

pub(crate) fn bytes(crc: u32) -> [u8; 3] {
    [
        ((crc >> 16) & 0xff) as u8,
        ((crc >> 8) & 0xff) as u8,
        (crc & 0xff) as u8,
    ]
}

#[cfg(test)]
mod tests {
    #[test]
    fn standard_check_value_matches_rfc_code() {
        assert_eq!(super::crc24(b"123456789"), 0x21_CF_02);
    }

    #[test]
    fn masked_reduction_matches_polynomial_division_for_every_byte() {
        let mut input = alloc::vec::Vec::new();
        let mut reference = super::CRC24_INIT;
        assert_eq!(super::crc24(&input), reference);
        for byte in 0..=u8::MAX {
            input.push(byte);
            reference ^= u32::from(byte) << 16;
            for _ in 0..8 {
                reference <<= 1;
                if reference & 0x0100_0000 != 0 {
                    reference ^= 0x0186_4cfb;
                }
            }
            assert_eq!(super::crc24(&input), reference);
        }
    }
}
