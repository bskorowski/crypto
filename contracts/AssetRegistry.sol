// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

contract AssetRegistry {
    enum Status { NONE, ACTIVE, REDEEMED }

    struct Asset {
        address owner;
        Status status;
    }

    struct Operation {
        uint256 id;
        string kind;
        bytes16 assetId;
        address from;
        address to;
        uint256 blockNumber;
        uint256 timestamp;
    }

    address public issuer;
    uint256 public operationCount;
    mapping(bytes16 => Asset) public assets;
    mapping(bytes16 => Operation[]) private history;

    event Issued(uint256 operationId, bytes16 indexed assetId, address indexed to);
    event Transferred(uint256 operationId, bytes16 indexed assetId, address indexed from, address indexed to);
    event Redeemed(uint256 operationId, bytes16 indexed assetId, address indexed owner);

    constructor() {
        issuer = msg.sender;
    }

    function issue(bytes16 assetId, address to) external {
        require(msg.sender == issuer, "only issuer can issue assets");
        require(assets[assetId].status == Status.NONE, "asset already exists");
        require(to != address(0), "invalid receiver");
        assets[assetId] = Asset(to, Status.ACTIVE);
        uint256 operationId = record(assetId, "ISSUE", address(0), to);
        emit Issued(operationId, assetId, to);
    }

    function transfer(bytes16 assetId, address to) external {
        Asset storage asset = assets[assetId];
        require(asset.status != Status.NONE, "asset does not exist");
        require(asset.owner == msg.sender, "sender is not the owner");
        require(asset.status == Status.ACTIVE, "asset already redeemed");
        require(to != address(0), "invalid receiver");
        asset.owner = to;
        uint256 operationId = record(assetId, "TRANSFER", msg.sender, to);
        emit Transferred(operationId, assetId, msg.sender, to);
    }

    function redeem(bytes16 assetId) external {
        Asset storage asset = assets[assetId];
        require(asset.status != Status.NONE, "asset does not exist");
        require(asset.owner == msg.sender, "sender is not the owner");
        require(asset.status == Status.ACTIVE, "asset already redeemed");
        asset.status = Status.REDEEMED;
        uint256 operationId = record(assetId, "REDEEM", msg.sender, address(0));
        emit Redeemed(operationId, assetId, msg.sender);
    }

    function getHistory(bytes16 assetId) external view returns (Operation[] memory) {
        return history[assetId];
    }

    function record(bytes16 assetId, string memory kind, address from, address to) private returns (uint256) {
        operationCount++;
        history[assetId].push(Operation(operationCount, kind, assetId, from, to, block.number, block.timestamp));
        return operationCount;
    }
}
