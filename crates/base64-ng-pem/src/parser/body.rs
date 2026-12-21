use alloc::{collections::TryReserveError, vec::Vec};

#[derive(Default)]
pub(crate) struct WipingBytes(Vec<u8>);

impl WipingBytes {
    pub(super) fn try_push(&mut self, byte: u8) -> Result<(), TryReserveError> {
        if self.0.len() == self.0.capacity() {
            // Vec growth can release an unwiped allocation. Keep the old
            // owner alive until the fallible replacement is complete.
            let mut next = Self::default();
            next.0
                .try_reserve_exact(self.0.capacity().saturating_mul(2).max(8))?;
            next.0.extend_from_slice(&self.0);
            *self = next;
        }
        self.0.push(byte);
        Ok(())
    }

    #[cfg(feature = "secrets")]
    pub(crate) fn into_vec(mut self) -> Vec<u8> {
        core::mem::take(&mut self.0)
    }
}

impl core::ops::Deref for WipingBytes {
    type Target = [u8];

    fn deref(&self) -> &Self::Target {
        &self.0
    }
}

impl Drop for WipingBytes {
    fn drop(&mut self) {
        #[cfg(feature = "secrets")]
        {
            self.0.resize(self.0.capacity(), 0);
            sanitization::wipe::bytes(&mut self.0);
        }
        #[cfg(not(feature = "secrets"))]
        base64_ng::secure_wipe(&mut self.0);
        #[cfg(test)]
        tests::observe_wipe(&self.0);
    }
}

#[cfg(test)]
mod tests {
    extern crate std;
    use core::cell::Cell;

    std::thread_local! {
        static WIPES: Cell<usize> = const { Cell::new(0) };
    }

    pub(super) fn observe_wipe(bytes: &[u8]) {
        if !bytes.is_empty() {
            assert!(bytes.iter().all(|&b| b == 0));
            WIPES.set(WIPES.get() + 1);
        }
    }

    #[test]
    #[cfg(feature = "secrets")]
    fn missing_end_boundary_wipes_every_body_allocation() {
        let mut input = b"-----BEGIN PRIVATE KEY-----\r\n".to_vec();
        for _ in 0..38 {
            input.extend_from_slice(&[b'Q'; 64]);
            input.extend_from_slice(b"\r\n");
        }
        WIPES.set(0);
        assert_eq!(
            crate::parse_pem_secret_block(
                &input,
                &crate::PemLabel::new("PRIVATE KEY").unwrap(),
                crate::PemLimits::default(),
                crate::PemParsePolicy::Strict,
            )
            .unwrap_err()
            .kind(),
            crate::PemErrorKind::MissingEndBoundary
        );
        assert!(WIPES.get() > 1);
    }

    #[test]
    fn growth_wipes_retired_bodies_and_preserves_input() {
        WIPES.set(0);
        let mut body = super::WipingBytes::default();
        for _ in 0..2400 {
            body.try_push(b'Q').unwrap();
        }
        assert_eq!(&*body, &[b'Q'; 2400]);
        let retired = WIPES.get();
        assert!(retired > 1);
        drop(body);
        assert_eq!(WIPES.get(), retired + 1);
    }
}
