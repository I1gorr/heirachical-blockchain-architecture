const hre = require("hardhat");

async function main() {
  console.log("Deploying ConsensusStorage contract...");

  const ConsensusStorage = await hre.ethers.getContractFactory("ConsensusStorage");
  const consensusStorage = await ConsensusStorage.deploy();

  await consensusStorage.waitForDeployment();

  const address = await consensusStorage.getAddress();
  console.log("ConsensusStorage deployed to:", address);
  console.log("\nAdd this to your backend .env file:");
  console.log(`CONTRACT_ADDRESS=${address}`);
}

main()
  .then(() => process.exit(0))
  .catch((error) => {
    console.error(error);
    process.exit(1);
  });

