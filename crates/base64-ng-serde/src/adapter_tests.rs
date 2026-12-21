#[cfg(not(feature = "std"))]
extern crate std;
use alloc::vec::Vec;
use std::panic::{AssertUnwindSafe, catch_unwind, panic_any};

use crate::adapter_secret::WipingOwnedInput;

#[test]
fn secret_serialization_rejects_an_ordinary_only_codec_before_delivery() {
    let mut output = Vec::new();
    let codec = base64_ng::compat::STANDARD_PADDED_PADDING_INDIFFERENT;
    let error = crate::adapter::serialize_secret_codec(
        &codec,
        &[0xa5; 256],
        &mut serde_json::Serializer::new(&mut output),
    )
    .unwrap_err();
    assert_eq!(
        std::string::ToString::to_string(&error),
        "base64 transform failed"
    );
    assert_eq!(output, [] as [u8; 0]);
}

#[test]
fn owned_secret_input_wipes_complete_capacity_during_unwind() {
    let mut encoded = Vec::with_capacity(32);
    encoded.extend_from_slice(b"c2VjcmV0");

    let result = catch_unwind(AssertUnwindSafe(|| {
        let input = WipingOwnedInput::new(&mut encoded);
        assert_eq!(input.as_slice(), b"c2VjcmV0");
        panic_any("injected secret decode panic");
    }));

    assert!(result.is_err());
    assert_eq!(encoded.len(), encoded.capacity());
    assert!(encoded.iter().all(|byte| *byte == 0));
}
