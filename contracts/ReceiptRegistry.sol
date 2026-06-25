// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/// @title ReceiptRegistry
/// @notice Anchors Risiti receipt fingerprints on Avalanche.
/// @dev    The app stores only a SHA-256 fingerprint (bytes32) of each receipt's
///         core facts on-chain — never the raw business data. Verification
///         recomputes the fingerprint off-chain and checks it was anchored here.
contract ReceiptRegistry {
    /// @notice fingerprint => unix timestamp it was first anchored (0 if never).
    mapping(bytes32 => uint256) public anchoredAt;

    /// @notice fingerprint => the address that anchored it.
    mapping(bytes32 => address) public anchoredBy;

    /// @notice Total number of fingerprints anchored.
    uint256 public total;

    event Anchored(bytes32 indexed fingerprint, address indexed by, uint256 timestamp);

    /// @notice Anchor a receipt fingerprint. Re-anchoring an existing one reverts,
    ///         so each receipt is recorded exactly once.
    function anchor(bytes32 fingerprint) external {
        require(anchoredAt[fingerprint] == 0, "already anchored");
        anchoredAt[fingerprint] = block.timestamp;
        anchoredBy[fingerprint] = msg.sender;
        total += 1;
        emit Anchored(fingerprint, msg.sender, block.timestamp);
    }

    /// @notice True if the fingerprint has been anchored.
    function isAnchored(bytes32 fingerprint) external view returns (bool) {
        return anchoredAt[fingerprint] != 0;
    }
}
